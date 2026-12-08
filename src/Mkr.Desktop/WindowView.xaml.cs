using System.Diagnostics;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Mkr.Core;

namespace Mkr.Desktop;

/// <summary>One row of the study table (display strings only).</summary>
public sealed class StudyRow
{
    public required IdentificationStudy Study { get; init; }
    public string Family => Study.Family.ToString();
    public string Gain { get; init; } = "";
    public string Tau { get; init; } = "";
    public string Delay { get; init; } = "";
    public string Error { get; init; } = "";
    public string Decision { get; init; } = "";
    public string When { get; init; } = "";
    public string Label => $"{Family} · {When} · {Decision}";
    /// <summary>Name read by assistive technology and UI tests: the label plus the short study identifier (kept off the screen).</summary>
    public string AutomationName => $"{Label} · {Study.Id.ToString()[..8]}";
}

public partial class WindowView : Window
{
    private static string[] ShortTitles =>
        new[] { Loc.T("step.project"), Loc.T("step.data"), Loc.T("step.diagnostic"), Loc.T("step.identification"), Loc.T("step.validation"), Loc.T("step.tuning"), Loc.T("step.block"), Loc.T("step.pi"), Loc.T("step.simulation"), Loc.T("step.report") };

    private readonly IImportStore _store;
    private readonly ICsvEngine _engine;
    private readonly Func<Project, IdentificationWorkspace> _createIdentification;
    private IReadOnlyList<JourneyStep> _steps = StudyJourney.Evaluate(null);
    private int _tab;
    private IdentificationWorkspace? _workspace;
    private CsvWorkspace? _csv;
    private Project? _project;
    private readonly List<RadioButton> _tabs = new();

    internal WindowView(IImportStore store, ICsvEngine engine, Func<Project, IdentificationWorkspace> createIdentification)
    {
        _store = store;
        _engine = engine;
        _createIdentification = createIdentification;
        InitializeComponent();
        ReflectTheme();       // Initialize() ran at startup: reflect the active choice in the menu
        BuildToolbar();
        var (versionNumber, _) = ProductIdentity.VersionOf(typeof(WindowView).Assembly);
        VersionText.Text = Loc.T("cs.application_windows", ProductIdentity.CommercialName, versionNumber);
        HomeTagline.Text = ProductIdentity.Tagline;
        Chart.CursorTextChanged += text => CursorText.Text = text.Length == 0 ? Loc.T("cs.survolez_le_graphique_pour_lire") : text;
        TitleBar.SizeChanged += (_, e) => LayoutTitle(e.NewSize.Width);
        StateChanged += (_, _) => ReflectWindowState();
        Loaded += (_, _) => ReflectWindowState();
        SizeChanged += (_, e) =>
        {
            ToolbarBand.Visibility = e.NewSize.Height < 820 ? Visibility.Collapsed : Visibility.Visible;     // low screens: the toolbar only repeats the navigation
            ApplyDensity(e.NewSize.Height < CompactHeight);
            ValuesColumn.Width = new GridLength(e.NewSize.Width < 1150 ? 240 : 300);
        };
        ThemeService.Changed += () => { if (_workspace is not null && StudyView.Visibility == Visibility.Visible) UpdateVerdictColour(); };
    }

    /// <summary>Below this window height (in device-independent pixels: a 1366×768 screen at 125 % or more) the chrome is made compact so the charts keep their room.</summary>
    private const double CompactHeight = 640;
    private bool _compact;

    /// <summary>Compact density: no screen title (the active stage names it), no study line, no ribbon note; the page below scrolls rather than clipping a chart.</summary>
    private void ApplyDensity(bool compact)
    {
        if (compact == _compact) return;
        _compact = compact;
        ScreenTitle.Visibility = compact ? Visibility.Collapsed : Visibility.Visible;
        ActiveStudy.Visibility = compact ? Visibility.Collapsed : Visibility.Visible;
        RibbonNote.Visibility = compact ? Visibility.Collapsed : Visibility.Visible;
        LayoutTitle(TitleBar.ActualWidth);
    }

    /// <summary>The step content fills the viewport but never gets smaller than the minimum that keeps a chart readable: below it, the page scrolls.</summary>
    /// <summary>
    /// The page body follows the scroll viewer's VIEWPORT (bound in XAML), never its outer size: sized to the outer size, the body exceeded the viewport as soon as one
    /// scroll bar existed, which made both bars appear and pushed the last line of the page (« Image exportée. ») out of view (CI capture, Identification 1366×768).
    /// Below the minimum size the page scrolls; above it, no bar appears.
    /// </summary>
    private void PageScrollSized(object sender, SizeChangedEventArgs args) { }

    /// <summary>Narrow windows put the stage chevrons on their own line under the title instead of clipping their labels; compact ones drop the title and give the whole line to the chevrons.</summary>
    private void LayoutTitle(double width)
    {
        var narrow = width < 1000 && !_compact;
        var wide = _compact;
        Grid.SetRow(Stages, narrow ? 1 : 0);
        Grid.SetColumn(Stages, narrow || wide ? 0 : 1);
        Grid.SetColumnSpan(Stages, narrow || wide ? 2 : 1);
        Stages.Margin = new Thickness(0, narrow ? 8 : 0, 0, 0);
    }

    private void CaptionMinimize(object sender, RoutedEventArgs args) => WindowState = WindowState.Minimized;
    private void CaptionMaximize(object sender, RoutedEventArgs args) => WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;
    private void CaptionClose(object sender, RoutedEventArgs args) => Close();

    /// <summary>A borderless maximised window overshoots the screen by the resize border: pull the content back inside, and show the matching glyph.</summary>
    private void ReflectWindowState()
    {
        var maximized = WindowState == WindowState.Maximized;
        RootFrame.Margin = new Thickness(0);          // the maximised rectangle is answered by the work area (WindowView.Chrome.cs): no overshoot to compensate
        MaximizeGlyph.Text = maximized ? "\uE923" : "\uE922";
    }

    private string _defaultFacts = "";

    /// <summary>The status bar carries the facts of the screen shown (identification: trial, points, window, fit), the project counts elsewhere.</summary>
    private void ApplyFacts()
    {
        StatusFacts.Text = _tab == 3 && _identification is { Facts.Length: > 0 } view ? view.Facts : _defaultFacts;
    }

    private bool _assisted = true;

    private void ReflectTheme()
    {
        MenuThemeSystem.IsChecked = ThemeService.Choice == ThemeChoice.System;
        MenuThemeLight.IsChecked = ThemeService.Choice == ThemeChoice.Light;
        MenuThemeDark.IsChecked = ThemeService.Choice == ThemeChoice.Dark;
    }

    private void MenuTheme(object sender, RoutedEventArgs args)
    {
        if (sender is MenuItem { Tag: string tag } && Enum.TryParse(tag, out ThemeChoice choice)) ThemeService.Apply(choice);
        ReflectTheme();
    }

    private void MenuMode(object sender, RoutedEventArgs args)
    {
        _assisted = ReferenceEquals(sender, MenuAssisted);
        MenuAssisted.IsChecked = _assisted;
        MenuExpert.IsChecked = !_assisted;
        UpdateNext();
    }

    private void MenuNewProject(object sender, RoutedEventArgs args)
    {
        if (StudyView.Visibility == Visibility.Visible) LeaveStudy();
        ProjectName.Focus();
    }

    private void MenuHome(object sender, RoutedEventArgs args) { if (StudyView.Visibility == Visibility.Visible) LeaveStudy(); }
    private void MenuQuit(object sender, RoutedEventArgs args) => Close();
    private void MenuDescription(object sender, RoutedEventArgs args) { if (StudyView.Visibility == Visibility.Visible) GoToDescription(); }
    private void MenuAudit(object sender, RoutedEventArgs args) { if (StudyView.Visibility == Visibility.Visible) OpenAudit(); }
    private void MenuTrialJournal(object sender, RoutedEventArgs args)
    {
        if (StudyView.Visibility != Visibility.Visible || _csv is null) return;
        try { new TrialJournalWindow(_csv) { Owner = this }.ShowDialog(); }
        catch (Exception error) { Trace.TraceError("trialjournal.open {0}", error.GetType().Name); }
    }
    private void MenuReview(object sender, RoutedEventArgs args) { if (StudyView.Visibility == Visibility.Visible) OpenReview(); }

    /// <summary>Quick access to the main stages, like a desktop toolbar; disabled until a project is open.</summary>
    private readonly List<Button> _toolbarButtons = new();

    private void BuildToolbar()
    {
        void Add(string glyph, string label, string tooltip, Action action, bool needsStudy)
        {
            var content = new StackPanel { Orientation = Orientation.Horizontal };
            content.Children.Add(new TextBlock { Text = glyph, FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 16, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 7, 0) });
            content.Children.Add(new TextBlock { Text = label, VerticalAlignment = VerticalAlignment.Center });
            var button = new Button { Style = (Style)FindResource("MkrBarButton"), Content = content, ToolTip = tooltip, Padding = new Thickness(10, 5, 10, 5), Foreground = (Brush)FindResource("MkrText") };
            button.SetResourceReference(Control.ForegroundProperty, "MkrText");
            System.Windows.Automation.AutomationProperties.SetName(button, label);
            button.Click += (_, _) => action();
            if (needsStudy) _toolbarButtons.Add(button);
            Toolbar.Children.Add(button);
        }
        void Separator() => Toolbar.Children.Add(new Border { Width = 1, Margin = new Thickness(6, 4, 6, 4), Background = (Brush)FindResource("MkrBorder") });
        Add("\uE80F", "Accueil", Loc.T("cs.liste_des_projets"), () => { if (StudyView.Visibility == Visibility.Visible) LeaveStudy(); }, false);
        Add("\uE81C", Loc.T("cs.journal_d_audit"), Loc.T("cs.journal_chaine_des_actions_du"), () => { if (StudyView.Visibility == Visibility.Visible) OpenAudit(); }, true);
        Separator();
        Add("\uE768", "Acquisition", Loc.T("cs.donnees_du_procede_import_csv"), () => SelectTab(1), true);
        Add("\uE9D9", "Identifier", Loc.T("cs.identification_du_modele_et_validation"), () => SelectTab(3), true);
        Add("\uE9F5", Loc.T("cs.regler_pid"), Loc.T("cs.reglage_guide_objectif_de_robustesse"), () => SelectTab(5), true);
        Add("\uE916", "Simuler", Loc.T("cs.simulation_en_boucle_fermee_du"), () => SelectTab(8), true);
        Add("\uE749", "Rapport", Loc.T("cs.fiche_d_etude"), () => SelectTab(9), true);
        foreach (var button in _toolbarButtons) button.IsEnabled = false;
    }

    private void SetToolbarEnabled(bool enabled) { foreach (var button in _toolbarButtons) button.IsEnabled = enabled; }

    /// <summary>Tabs of the study path (Données → Diagnostic → Identification → Validation → Réglage → Simulation → Rapport), in order.</summary>
    private static readonly int[] PathTabs = { 1, 2, 3, 4, 5, 8, 9 };
    private int? _nextTab;

    /// <summary>
    /// The status-bar button of a desktop wizard (assisted mode only). On a screen of the path it leads to the following screen of the path
    /// (disabled, with the reason, while that step is closed); elsewhere it leads to the next step the project can do. No button on the last screen.
    /// </summary>
    private void UpdateNext()
    {
        _nextTab = null;
        if (!(_assisted && StudyView.Visibility == Visibility.Visible)) { NextButton.Visibility = Visibility.Collapsed; return; }
        var position = Array.IndexOf(PathTabs, _tab);
        if (position >= 0)
        {
            if (position == PathTabs.Length - 1) { NextButton.Visibility = Visibility.Collapsed; return; }
            var target = PathTabs[position + 1];
            var step = _steps[target];
            _nextTab = target;
            NextButton.Visibility = Visibility.Visible;
            NextButton.Content = Loc.T("nav.next", ShortTitles[target]) + "  \u203A";
            NextButton.IsEnabled = step.State != StepState.Blocked;
            NextButton.ToolTip = step.State == StepState.Blocked ? Loc.T("cs.etape_indisponible", step.Detail) : $"{step.Title} ({StateName(step)}). {step.Detail}";
            return;
        }
        var next = StudyJourney.NextStep(_steps);
        NextButton.Visibility = next is null ? Visibility.Collapsed : Visibility.Visible;
        if (next is null) return;
        _nextTab = next.Number - 1;
        NextButton.Content = Loc.T("nav.next", ShortTitles[next.Number - 1]) + "  \u203A";
        NextButton.ToolTip = $"{next.Title}. {next.Detail}";
        NextButton.IsEnabled = _tab != next.Number - 1;
    }

    private void GoToNext(object sender, RoutedEventArgs args)
    {
        if (_nextTab is { } tab) SelectTab(tab);
    }

    private void WindowKeyDown(object sender, System.Windows.Input.KeyEventArgs args)
    {
        if (args.Key != System.Windows.Input.Key.F1) return;
        args.Handled = true;
        OpenHelp(sender, args);
    }

    private void OpenHelp(object sender, RoutedEventArgs args) => new HelpWindow { Owner = this }.ShowDialog();

    private void MenuLanguage(object sender, RoutedEventArgs args)
    {
        if (sender is not MenuItem { Tag: string language }) return;
        Loc.Remember(language);
        MessageBox.Show(this, Loc.T("menu.language.restart"), ProductIdentity.CommercialName, MessageBoxButton.OK, MessageBoxImage.Information);
    }

    private void OpenAbout(object sender, RoutedEventArgs args) => new AboutWindow { Owner = this }.ShowDialog();
    private void OpenCatalogue(object sender, RoutedEventArgs args) => BlockCatalogueWindow.OpenFor(this, _csv is null ? null : _csv.ReadLoopBrief);

    // ---------- home ----------
    private void ProjectSelected(object sender, SelectionChangedEventArgs args)
    {
        _project = ProjectList.SelectedItem as Project;
        ActiveProject.Text = _project is null ? Loc.T("cs.aucun_projet_selectionne") : _project.Name;
        OpenStudy.IsEnabled = _project is not null;
    }

    /// <summary>« Ouvrir le projet sélectionné » (and double-click): one window, so the project opens in the workspace on its data tab.</summary>
    private void OpenProject(object sender, RoutedEventArgs args)
    {
        if (ProjectList.SelectedItem is not Project)
        {
            if (sender is not DataGrid) MessageBox.Show(this, Loc.T("cs.selectionnez_un_projet_dans_la"), "MKR");
            return;
        }
        EnterStudy(sender, args);
        SelectTab(1);
    }

    // ---------- study workspace ----------
    private void EnterStudy(object sender, RoutedEventArgs args)
    {
        if (ProjectList.SelectedItem is not Project project) return;
        _project = project;
        HomeView.Visibility = Visibility.Collapsed;
        StudyView.Visibility = Visibility.Visible;
        SetToolbarEnabled(true);
        Title = Loc.T("cs.orias", project.Name);
        LoadStudy();
    }

    private void LeaveStudy()
    {
        ReleaseStepHost();
        StudyView.Visibility = Visibility.Collapsed;
        SetToolbarEnabled(false);
        NextButton.Visibility = Visibility.Collapsed;
        HomeView.Visibility = Visibility.Visible;
        Title = Loc.T("cs.orias_espace_projets");
    }

    private static string StateGlyph(StepState state) => state switch { StepState.Done => "", StepState.Ready => "", _ => "" };
    private static string StateName(JourneyStep step) => StepStatusText.Name(step.ExplicitStatus);

    private void LoadStudy(bool keepIdentification = false)
    {
        if (_project is null) return;
        try
        {
            ReleaseStepHost(keepIdentification);
            _csv = new CsvWorkspace(_project, _store, _engine);
            _workspace = _createIdentification(_project);
            var brief = _csv.ReadLoopBrief();
            var imports = _workspace.Sources().Count;
            var studies = _workspace.Studies();
            var accepted = studies.Count(study => study.IsAcceptedForTuning);
            var described = new[] { brief.Tag, brief.ControlledQuantity, brief.OperatingPoint, brief.Objective, brief.Description }.Any(text => !string.IsNullOrWhiteSpace(text));
            // an accepted model whose dependencies changed since its calculation is OBSOLETE (ADR 0009): the journey says why and what to do. Only a read: a store without history, or studies without
            // recorded dependencies (legacy), give 0 and the journey behaves as before.
            var obsolete = _store is IConfigurationHistory history
                ? StudyObsolescence.CountObsoleteModels(studies, ProjectConfiguration.Replay(history.ListConfiguration(_project.Id).Select(record => record.Change))) : 0;
            _steps = StudyJourney.Evaluate(new ProjectFacts(described, imports, studies.Count, accepted, obsolete));
            _defaultFacts = Loc.T("cs.enregistrements_etudes_modeles_acceptes", imports, studies.Count, accepted);
            StatusFacts.Text = _defaultFacts;
            InspectorFacts.Text = $"{_project.Name}\nBoucle : {(string.IsNullOrWhiteSpace(brief.Tag) ? "non renseignée" : brief.Tag)}\nEnregistrements : {imports}\nÉtudes : {studies.Count}\nModèles acceptés : {accepted}" +
                (StudyJourney.NextStep(_steps) is { } next ? Loc.T("cs.prochaine_etape", next.Number, next.Title, next.Detail) : "");
            ProjectAdviceText.Text = ProjectAdvice.Describe(ProjectAdvice.Conclude(new ProjectFacts(described, imports, studies.Count, accepted, obsolete)));
            var rows = studies.OrderByDescending(study => study.CalculatedAt).Select(Row).ToList();
            StudyGrid.ItemsSource = rows;
            StudyPicker.ItemsSource = rows;
            BuildTabs();
            if (rows.Count > 0) StudyGrid.SelectedIndex = 0; else ShowStudy(null);
        }
        catch (Exception error)
        {
            Trace.TraceError("project.facts {0}", error.GetType().Name);
            _steps = StudyJourney.Evaluate(null);
            InspectorFacts.Text = Loc.T("cs.impossible_de_lire_l_etat");
            ProjectAdviceText.Text = "";
            BuildTabs();
        }
    }

    private static StudyRow Row(IdentificationStudy study)
    {
        var result = study.Result;
        string F(double v) => v.ToString("G4", CultureInfo.CurrentCulture);
        return new StudyRow
        {
            Study = study,
            Gain = $"{F(result.Gain)} {study.PvUnit}/{study.MvUnit}",
            Tau = result.TauSeconds is { } tau ? (result.SecondTauSeconds is { } fast ? $"{F(tau)} / {F(fast)}" : F(tau)) : "—",
            Delay = F(result.DelaySeconds),
            Error = $"{F(result.Validation.Rmse)} {study.PvUnit}",
            Decision = study.IsAcceptedForTuning ? Loc.T("cs.accepte_2") : Loc.T("cs.refuse_4"),
            When = study.CalculatedAt.ToLocalTime().ToString("g", CultureInfo.CurrentCulture)
        };
    }

    private static readonly string[] NavGlyphs =
        { "\uE80F", "\uE8F1", "\uE9D9", "\uE9D2", "\uE73E", "\uE9F5", "\uE8C8", "\uE8EF", "\uE768", "\uE749" };

    /// <summary>Vertical navigation: one item per step of the journey, with its state (done, ready, closed).</summary>
    private void BuildTabs()
    {
        TabStrip.Children.Clear();
        _tabs.Clear();
        foreach (var step in _steps)
        {
            var index = step.Number - 1;
            var content = new StackPanel { Orientation = Orientation.Horizontal };
            content.Children.Add(new TextBlock { Text = NavGlyphs[index], FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 16, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 10, 0), Width = 20 });
            content.Children.Add(new TextBlock { Text = ShortTitles[index], VerticalAlignment = VerticalAlignment.Center });
            if (step.State != StepState.Ready)
            {
                // Grayscale anti-aliasing: under reduced opacity the default sub-pixel (ClearType) rendering coloured the thin tick pink in the light theme (CI capture, Validation).
                var mark = new TextBlock { Text = step.State == StepState.Done ? "\uE73E" : "\uE72E", FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 11, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(8, 0, 0, 0), Opacity = 0.75 };
                TextOptions.SetTextRenderingMode(mark, TextRenderingMode.Grayscale);
                content.Children.Add(mark);
            }
            var tab = new RadioButton { Style = (Style)FindResource("MkrNavItem"), GroupName = "Steps", IsChecked = index == _tab, Content = content };
            System.Windows.Automation.AutomationProperties.SetName(tab, Loc.T("cs.etape", step.Number, step.Title, StateName(step)));
            System.Windows.Automation.AutomationProperties.SetAutomationId(tab, "Step" + step.Number);
            tab.ToolTip = StateName(step) + " — " + step.Detail;
            tab.Checked += (_, _) => { _tab = index; BuildRibbon(); };
            _tabs.Add(tab);
            TabStrip.Children.Add(tab);
        }
        BuildStages();
        BuildRibbon();
    }

    /// <summary>The seven stages of a regulation study as chevrons, like the reference screens: done, current, ahead.</summary>
    private static readonly (string Title, int[] Steps, int Tab)[] StageMap =
    {
        (Loc.T("cs.donnees"), new[] { 0, 1 }, 1), ("Diagnostic", new[] { 2 }, 2), ("Identification", new[] { 3 }, 3), ("Validation", new[] { 4 }, 4),
        (Loc.T("cs.reglage_2"), new[] { 5, 6, 7 }, 5), ("Simulation", new[] { 8 }, 8), ("Rapport", new[] { 9 }, 9)
    };

    private void BuildStages()
    {
        Stages.Children.Clear();
        Stages.ColumnDefinitions.Clear();
        for (var i = 0; i < StageMap.Length; i++)
        {
            var (title, steps, tab) = StageMap[i];
            Stages.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            var current = steps.Contains(_tab);
            var done = _steps.Count > 0 && steps.All(s => _steps[s].State == StepState.Done);
            var closed = _steps.Count > 0 && _steps[steps[0]].State == StepState.Blocked;
            var fill = current ? "MkrNavy" : done ? "MkrSurfaceAlt" : "MkrSurface";
            var chevron = new System.Windows.Shapes.Polygon
            {
                Points = new PointCollection { new Point(0, 0), new Point(88, 0), new Point(100, 50), new Point(88, 100), new Point(0, 100), new Point(12, 50) },
                Stretch = Stretch.Fill, StrokeThickness = 1, Margin = new Thickness(i == 0 ? 0 : -6, 0, 0, 0)
            };
            chevron.SetResourceReference(System.Windows.Shapes.Shape.FillProperty, fill);
            chevron.SetResourceReference(System.Windows.Shapes.Shape.StrokeProperty, current ? "MkrNavy" : "MkrBorder");
            var label = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center, IsHitTestVisible = false };
            if (done || closed)
                label.Children.Add(new TextBlock { Text = done ? "\uE73E" : "\uE72E", FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 12, Margin = new Thickness(0, 0, 6, 0), VerticalAlignment = VerticalAlignment.Center,
                                                   Foreground = (Brush)FindResource(current ? "MkrNavyText" : done ? "MkrSuccess" : "MkrMuted") });
            var text = new TextBlock { Text = Loc.T("stage." + i), FontWeight = current ? FontWeights.SemiBold : FontWeights.Normal, VerticalAlignment = VerticalAlignment.Center };
            text.SetResourceReference(TextBlock.ForegroundProperty, current ? "MkrNavyText" : closed ? "MkrMuted" : "MkrText");
            label.Children.Add(text);
            var cell = new Grid { Cursor = System.Windows.Input.Cursors.Hand, Background = Brushes.Transparent };
            cell.Children.Add(chevron);
            cell.Children.Add(label);
            var target = tab;
            cell.MouseLeftButtonUp += (_, _) => SelectTab(target);
            System.Windows.Automation.AutomationProperties.SetName(cell, Loc.T("cs.etape_2", title));
            System.Windows.Automation.AutomationProperties.SetAutomationId(cell, "Stage" + (i + 1));
            cell.ToolTip = _steps.Count > 0 ? _steps[steps[0]].Detail : title;
            Grid.SetColumn(cell, i);
            Stages.Children.Add(cell);
        }
    }

    private Button Command(string glyph, string label, string tooltip, Action action, bool enabled = true)
    {
        var content = new StackPanel { HorizontalAlignment = HorizontalAlignment.Center };
        content.Children.Add(new TextBlock { Text = glyph, FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 22, HorizontalAlignment = HorizontalAlignment.Center });
        content.Children.Add(new TextBlock { Text = label, FontSize = 11, TextAlignment = TextAlignment.Center, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 0), MaxWidth = 86 });
        var button = new Button { Style = (Style)FindResource("MkrRibbonButton"), Content = content, ToolTip = tooltip, IsEnabled = enabled };
        System.Windows.Automation.AutomationProperties.SetName(button, label);
        button.Click += (_, _) => action();
        return button;
    }

    private void BuildRibbon()
    {
        RibbonCommands.Children.Clear();
        if (_steps.Count == 0) return;
        var step = _steps[_tab];
        ScreenTitle.Text = Loc.T("screen." + _tab);
        BuildStages();
        var open = step.State != StepState.Blocked;
        var selected = (StudyGrid.SelectedItem as StudyRow)?.Study;
        switch (_tab)
        {
            case 0:
                RibbonCommands.Children.Add(Command("", "Accueil", Loc.T("cs.retourner_a_la_liste_des"), LeaveStudy));
                RibbonCommands.Children.Add(Command("", Loc.T("cs.description_de_la_boucle"), Loc.T("cs.repere_grandeur_reglee_point_de"), () => GoToDescription()));
                RibbonCommands.Children.Add(Command("", Loc.T("cs.journal_d_audit"), Loc.T("cs.journal_chaine_des_actions_du"), OpenAudit));
                break;
            case 1:
                break;                      // shown in the workspace itself: the data and process view (UpdateStepHost)
            case 2:
            case 3:
                break;                      // shown in the workspace itself: the identification view (UpdateStepHost)
            case 4:
                RibbonCommands.Children.Add(Command("", Loc.T("cs.revue_de_l_etude"), Loc.T("cs.statut_de_revue_calcule_verifie"), OpenReview, selected is not null));
                break;
            case 5:
                break;                      // the guided tuning is shown in the workspace itself (UpdateStepHost)
            case 6:
                RibbonCommands.Children.Add(Command("\uE8F1", Loc.T("cs.catalogue_des_blocs_constructeurs"), Loc.T("cs.schneider_et_siemens_compatibilites_et"), () => OpenCatalogue(this, new RoutedEventArgs())));
                break;
            case 7:
                if (selected is { Family: ModelFamily.Integrateur })
                    RibbonCommands.Children.Add(Command("\uE9D2", Loc.T("cs.reglage_integrateur"), Loc.T("cs.regle_simc_des_procedes_integrateurs_3"), () => OpenWindow(() => new IntegratorWindow(_workspace!, selected)), open));
                break;
            case 8:
                RibbonCommands.Children.Add(Command("\uE916", _openLoop ? Loc.T("cs.boucle_fermee") : Loc.T("cs.boucle_ouverte"), _openLoop ? Loc.T("cs.revenir_a_la_comparaison_pi") : Loc.T("cs.reponse_du_modele_a_un"), () => { _openLoop = !_openLoop; BuildRibbon(); }, open && selected is not null));
                break;
            case 9:
                break;                      // shown in the workspace itself: the final validation view (UpdateStepHost), which exports the study sheet

        }
        UpdateStepHost(selected, open);
        StudyTablePanel.Visibility = _tab == 4 ? Visibility.Visible : Visibility.Collapsed;     // the study table only serves the validation view
        // chart commands are at hand whenever the chart (not a hosted step view) is shown
        if (StepHost.Visibility != Visibility.Visible)
        {
            RibbonCommands.Children.Add(new Border { Width = 1, Margin = new Thickness(8, 6, 8, 6), Background = (Brush)FindResource("MkrBorder") });
            RibbonCommands.Children.Add(Command("\uE740", _focusChart ? Loc.T("cs.reduire") : "Agrandir", Loc.T("cs.donner_tout_l_espace_au"), () => { ToggleChartFocus(); BuildRibbon(); }));
            RibbonCommands.Children.Add(Command("\uE71E", Loc.T("cs.vue_complete"), Loc.T("cs.revenir_a_l_horizon_complet"), () => Chart.ResetView()));
            RibbonCommands.Children.Add(Command("\uEB9F", Loc.T("cs.exporter_l_image"), Loc.T("cs.enregistrer_le_graphique_en_png"), () => ExportImage(this, new RoutedEventArgs())));
            RibbonCommands.Children.Add(Command("\uE74E", Loc.T("cs.exporter_les_donnees"), Loc.T("cs.enregistrer_toutes_les_courbes_en"), () => ExportData(this, new RoutedEventArgs())));
        }
        RibbonNote.Text = open ? step.Detail : Loc.T("cs.etape_fermee", step.Detail);
        RibbonHost.Visibility = RibbonCommands.Children.Count == 0 ? Visibility.Collapsed : Visibility.Visible;     // no empty command band
        ApplyFacts();
        UpdateNext();
    }

    // ---------- step views hosted in the workspace ----------
    private string? _hostKey;
    private IStepView? _hosted;
    private UIElement? _hostChild;           // what the guided tuning / simulation branch put into the host (its own view or a scroller around it)

    /// <summary>Releases the hosted view (cancels its pending calculations) and forgets it so that the next evaluation rebuilds it.</summary>
    private void ReleaseStepHost(bool keepIdentification = false)
    {
        _hosted?.Cancel();
        _hosted = null;
        _hostChild = null;
        _hostKey = null;
        _openLoop = false;
        if (!keepIdentification && _identification is not null) { _identification.Cancel(); _identification = null; }
        _diagnostic = null;
        if (!keepIdentification && _data is not null) { _data.Cancel(); _data = null; _dataHost = null; }
        StepHost.Child = null;
        StepHost.Visibility = Visibility.Collapsed;
    }

    private static TextBlock Placeholder(string text) => new()
    {
        Text = text, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(24, 20, 24, 0), FontSize = 15
    };

    /// <summary>A view that needs more room than the workspace offers scrolls as a whole instead of squeezing its result areas.</summary>
    private static ScrollViewer Scrolling(UserControl view, double minimumHeight)
    {
        view.MinHeight = minimumHeight;
        return new ScrollViewer { Content = view, VerticalScrollBarVisibility = ScrollBarVisibility.Auto, HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled };
    }

    private IdentificationView? _identification;
    private CsvView? _data;
    private DiagnosticView? _diagnostic;
    private bool _openLoop;                   // simulation tab: the open-loop response instead of the closed-loop PI comparison
    private UIElement? _dataHost;

    private static bool IsIdentificationTab(int tab) => tab is 3 or 7;

    /// <summary>
    /// Shows the step view belonging to the selected tab inside the workspace: the identification view (signals, identification, validation and PI tunings,
    /// one instance shared by those tabs so that the user's inputs survive), the guided tuning (strategy) and the closed-loop simulation. Guided tuning and
    /// simulation are rebuilt only when the tab, the study or the tuning changes. A closed step says why instead.
    /// </summary>
    private void UpdateStepHost(IdentificationStudy? selected, bool open)
    {
        if (_workspace is null || !(IsIdentificationTab(_tab) || _tab is 1 or 2 or 5 or 6 or 8 or 9))
        {
            if (StepHost.Visibility == Visibility.Visible) { StepHost.Child = null; StepHost.Visibility = Visibility.Collapsed; }
            _hosted?.Cancel();
            _hosted = null;
            _hostKey = null;
            return;
        }
        if (_tab == 1)
        {
            _hosted?.Cancel();
            _hosted = null;
            _hostKey = "data";
            StepHost.Visibility = Visibility.Visible;
            try
            {
                if (_data is null)
                {
                    _data = new CsvView(_csv!);
                    _data.IdentificationRequested += (_, _) => SelectTab(3);
                    _data.DataChanged += (_, _) => RefreshAfterChange();
                }
                if (_dataHost is null) { _data.MinHeight = 420; _dataHost = _data; }
                if (!ReferenceEquals(StepHost.Child, _dataHost)) StepHost.Child = _dataHost;
            }
            catch (Exception error)
            {
                Trace.TraceError("step.host {0}", error.GetType().Name);
                StepHost.Child = Placeholder(Loc.T("cs.impossible_d_afficher_cette_etape"));
            }
            return;
        }
        if (_tab == 2)
        {
            _hosted?.Cancel();
            _hosted = null;
            _hostKey = "diagnostic";
            StepHost.Visibility = Visibility.Visible;
            try
            {
                _diagnostic = new DiagnosticView(_csv!);
                StepHost.Child = _diagnostic;
            }
            catch (Exception error)
            {
                Trace.TraceError("step.host {0}", error.GetType().Name);
                StepHost.Child = Placeholder(Loc.T("cs.impossible_d_afficher_cette_etape"));
            }
            return;
        }
        if (IsIdentificationTab(_tab))
        {
            _hosted?.Cancel();
            _hosted = null;
            _hostKey = "identification";
            StepHost.Visibility = Visibility.Visible;
            if (!open)
            {
                StepHost.Child = Placeholder(_steps[_tab].Detail);
                return;
            }
            try
            {
                if (_identification is null)
                {
                    _identification = new IdentificationView(_workspace, selected);
                    _identification.StudiesChanged += (_, _) => RefreshAfterChange();
                    _identification.FactsChanged += (_, _) => ApplyFacts();
                }
                if (!ReferenceEquals(StepHost.Child, _identification)) StepHost.Child = _identification;
            }
            catch (Exception error)
            {
                Trace.TraceError("step.host {0}", error.GetType().Name);
                StepHost.Child = Placeholder(Loc.T("cs.impossible_d_afficher_cette_etape"));
            }
            return;
        }
        PiStudy? tuning = null;
        if (_tab is 6 or 8 && selected is not null)
            tuning = _workspace.PiStudies(selected.Id).OrderByDescending(item => item.CalculatedAt).FirstOrDefault();
        var key = $"{_tab}|{selected?.Id}|{selected?.IsAcceptedForTuning}|{tuning?.Id}|{open}|{_openLoop}";
        if (key == _hostKey && _hostChild is not null && ReferenceEquals(StepHost.Child, _hostChild)) return;
        _hosted?.Cancel();
        _hosted = null;
        _hostChild = null;
        _hostKey = key;
        StepHost.Visibility = Visibility.Visible;
        if (!open || selected is null || !selected.IsAcceptedForTuning)
        {
            StepHost.Child = Placeholder(selected is null
                ? Loc.T("cs.aucune_etude_affichee_identifiez_le")
                : Loc.T("cs.le_modele_affiche_n_a"));
            return;
        }
        try
        {
            if (_tab == 5)
            {
                var view = new GuidedTuningView(_workspace, selected) { ShowClose = false };
                _hosted = view;
                { view.MinHeight = 420; StepHost.Child = _hostChild = view; }
            }
            else if (_tab == 9)
            {
                var view = new ReportView(_workspace, selected);
                _hosted = view;
                StepHost.Child = _hostChild = view;
            }
            else if (_tab == 8 && _openLoop)
            {
                if (selected.Family != ModelFamily.FOPDT)
                    StepHost.Child = Placeholder(Loc.T("cs.la_simulation_en_boucle_ouverte_2"));
                else
                {
                    var view = new OpenLoopView(_workspace, selected);
                    _hosted = view;
                    StepHost.Child = _hostChild = view;
                }
            }
            else if (tuning is null)
                StepHost.Child = Placeholder(Loc.T("cs.aucun_reglage_pi_enregistre_pour"));
            else if (_tab == 6)
            {
                var view = new BlockTargetView(_workspace, selected, tuning) { ShowClose = false };
                _hosted = view;
                StepHost.Child = _hostChild = Scrolling(view, 760);
            }
            else
            {
                var view = new SimulationView(_workspace, selected, tuning);
                _hosted = view;
                StepHost.Child = _hostChild = view;
            }
        }
        catch (Exception error)
        {
            Trace.TraceError("step.host {0}", error.GetType().Name);
            StepHost.Child = Placeholder(Loc.T("cs.impossible_d_afficher_cette_etape"));
        }
    }

    private void SelectTab(int index)
    {
        if (index >= 0 && index < _tabs.Count) _tabs[index].IsChecked = true;
    }

    /// <summary>« Description de la boucle »: the process description lives in the data view (Procédé tab).</summary>
    private void GoToDescription()
    {
        SelectTab(1);
        _data?.ShowLoopDescription();
    }

    /// <summary>A study or a tuning was saved from a hosted view: refresh the table, the journey and the inspector without losing the view.</summary>
    private void RefreshAfterChange()
    {
        if (_project is null) return;
        LoadStudy(keepIdentification: true);
    }

    private void OpenWindow(Func<Window> create)
    {
        if (_workspace is null) return;
        try { create().ShowDialogOwned(this); }
        catch (Exception error)
        {
            Trace.TraceError("window.open {0}", error.GetType().Name);
            MessageBox.Show(this, Loc.T("cs.impossible_douvrir_cette_fenetre_verifiez"), "MKR", MessageBoxButton.OK, MessageBoxImage.Error);
        }
        LoadStudy();
    }

    /// <summary>Opens a window that needs the last saved PI tuning of the displayed study, or says what to do first.</summary>
    private void OpenWithTuning(Func<PiStudy, Window> create)
    {
        if (_workspace is null || (StudyGrid.SelectedItem as StudyRow)?.Study is not { } study) return;
        var tuning = _workspace.PiStudies(study.Id).OrderByDescending(item => item.CalculatedAt).FirstOrDefault();
        if (tuning is null)
        {
            RibbonNote.Text = Loc.T("cs.aucun_reglage_pi_enregistre_pour_2");
            return;
        }
        OpenWindow(() => create(tuning));
    }

    private void OpenAudit()
    {
        if (_csv is null) return;
        try { new AuditWindow(_csv) { Owner = this }.ShowDialog(); }
        catch (Exception error) { Trace.TraceError("audit.open {0}", error.GetType().Name); }
    }

    private void OpenReview()
    {
        if (_workspace is null || (StudyGrid.SelectedItem as StudyRow)?.Study is not { } study) return;
        try { new ReviewWindow(_workspace, study.Id, study.Label) { Owner = this }.ShowDialog(); }
        catch (Exception error) { Trace.TraceError("review.open {0}", error.GetType().Name); }
    }

    // ---------- values panel and chart ----------
    private void StudySelected(object sender, SelectionChangedEventArgs args)
    {
        if (!ReferenceEquals(StudyPicker.SelectedItem, StudyGrid.SelectedItem)) StudyPicker.SelectedItem = StudyGrid.SelectedItem;
        ShowStudy((StudyGrid.SelectedItem as StudyRow)?.Study);
    }

    private void PickerChanged(object sender, SelectionChangedEventArgs args)
    {
        if (StudyPicker.SelectedItem is not null && !ReferenceEquals(StudyPicker.SelectedItem, StudyGrid.SelectedItem)) StudyGrid.SelectedItem = StudyPicker.SelectedItem;
    }

    private void ToggleTable(object sender, RoutedEventArgs args)
    {
        var show = StudyGrid.Visibility != Visibility.Visible;
        StudyGrid.Visibility = show ? Visibility.Visible : Visibility.Collapsed;
        TableToggle.Content = (show ? "▾ " : "▸ ") + Loc.T("cs.tableau_des_etudes_d_identification");
    }

    private bool _focusChart;

    /// <summary>Gives the whole workspace to the chart: values panel and study table are hidden until toggled back.</summary>
    private void ToggleChartFocus()
    {
        _focusChart = !_focusChart;
        ValuesColumn.Width = new GridLength(_focusChart ? 0 : 300);
        ValuesPanel.Visibility = _focusChart ? Visibility.Collapsed : Visibility.Visible;
        TableToggle.Visibility = _focusChart ? Visibility.Collapsed : Visibility.Visible;
        if (_focusChart) StudyGrid.Visibility = Visibility.Collapsed;
        CursorText.Text = _focusChart ? Loc.T("cs.graphique_agrandi_cliquez_de_nouveau") : CursorText.Text;
    }
    private void TrialChanged(object sender, RoutedEventArgs args) { if (IsLoaded) ShowStudy((StudyGrid.SelectedItem as StudyRow)?.Study); }

    private void UpdateVerdictColour()
    {
        var study = (StudyGrid.SelectedItem as StudyRow)?.Study;
        Verdict.Background = study is null ? (Brush)FindResource("MkrBorderStrong") : (Brush)FindResource(study.IsAcceptedForTuning ? "MkrSuccess" : "MkrDanger");
    }

    private void ShowStudy(IdentificationStudy? study)
    {
        if (study is null)
        {
            ActiveStudy.Text = Loc.T("cs.etude_aucune");
            VerdictText.Text = Loc.T("cs.aucune_etude");
            ValuesText.Text = "";
            ValuesNote.Text = _steps.Count > 3 && _steps[3].State == StepState.Blocked ? Loc.T("cs.importez_des_donnees_onglet_donnees") : Loc.T("cs.aucune_identification_enregistree_ouvrez_l");
            Chart.SetTracks(Array.Empty<ChartTrack>());
            UpdateVerdictColour();
            BuildRibbon();
            return;
        }
        var result = study.Result;
        ActiveStudy.Text = Loc.T("cs.etude_2", study.Family, study.CalculatedAt.ToLocalTime()) + (study.IsAcceptedForTuning ? Loc.T("cs.modele_accepte") : Loc.T("cs.modele_refuse_3"));
        VerdictText.Text = study.IsAcceptedForTuning ? Loc.T("cs.modele_accepte_2") : Loc.T("cs.modele_refuse_2");
        UpdateVerdictColour();
        string F(double v) => v.ToString("G5", CultureInfo.CurrentCulture);
        var lines = new List<string> { Loc.T("cs.famille", study.Family), $"K  {F(result.Gain)} {study.PvUnit}/{study.MvUnit}" };
        if (result.TauSeconds is { } tau) lines.Add(result.SecondTauSeconds is { } fast ? $"τ₁  {F(tau)} s\nτ₂  {F(fast)} s" : $"τ  {F(tau)} s");
        lines.Add($"θ  {F(result.DelaySeconds)} s");
        lines.Add(Loc.T("cs.prudent_s_2", F(result.TuningDelaySeconds)));
        lines.Add(Loc.T("cs.rmse_valid", F(result.Validation.Rmse), study.PvUnit));
        if (result.Validation.RSquared is { } r2) lines.Add(Loc.T("cs.r2_valid", F(r2)));
        ValuesText.Text = string.Join("\n", lines);
        ValuesNote.Text = study.IsAcceptedForTuning
            ? Loc.T("cs.valide_sur_un_essai_independant")
            : $"Refusé : {(study.Assessment is { Reasons.Length: > 0 } a ? string.Join(", ", a.Reasons) : "critères non satisfaits")}. Aucun réglage n'en est déduit.";

        var fit = ShowValidation.IsChecked == true ? result.Validation : result.Training;
        var seconds = fit.Points.Select(p => p.Seconds).ToArray();
        var step = fit.InputStep;
        var horizon = seconds.Length > 0 ? seconds[^1] : 1;
        Chart.XLabel = Loc.T("cs.temps_depuis_l_echelon_de");
        Chart.SetTracks(new[]
        {
            new ChartTrack(ShowValidation.IsChecked == true ? Loc.T("cs.reponse_observee_et_modele_essai") : Loc.T("cs.reponse_observee_et_modele_essai_2"), study.PvUnit, new[]
            {
                new ChartSeries(Loc.T("cs.observee"), "MkrSignal1", seconds, fit.Points.Select(p => p.Observed).ToArray()),
                new ChartSeries(Loc.T("cs.modele_2"), "MkrSignal2", seconds, fit.Points.Select(p => p.Predicted).ToArray())
            }) { Weight = 2, YLabel = Loc.T("cs.mesure", study.PvUnit) },
            new ChartTrack(Loc.T("cs.commande_sortie_du_regulateur_ecart"), study.MvUnit, new[]
            {
                new ChartSeries(Loc.T("cs.echelon_applique"), "MkrSignal3", new[] { -horizon * 0.05, 0, 0, horizon }, new[] { 0, 0, step, step })
            }) { YLabel = $"MV ({study.MvUnit})" }
        });
        BuildRibbon();
    }

    private void ResetZoom(object sender, RoutedEventArgs args) => Chart.ResetView();

    private void ExportImage(object sender, RoutedEventArgs args)
    {
        var dialog = new Microsoft.Win32.SaveFileDialog { Filter = Loc.T("cs.image_png_png_png"), FileName = "courbes-etude.png" };
        if (dialog.ShowDialog(this) != true) return;
        try { Chart.ExportPng(dialog.FileName); CursorText.Text = Loc.T("cs.image_exportee"); }
        catch (Exception error) when (error is System.IO.IOException or UnauthorizedAccessException)
        { CursorText.Text = Loc.T("cs.export_impossible_verifiez_le_dossier"); }
    }

    private void ExportData(object sender, RoutedEventArgs args)
    {
        var dialog = new Microsoft.Win32.SaveFileDialog { Filter = Loc.T("cs.csv_csv_csv"), FileName = "courbes-etude.csv" };
        if (dialog.ShowDialog(this) != true) return;
        try { Chart.ExportCsv(dialog.FileName); CursorText.Text = Loc.T("cs.donnees_exportees"); }
        catch (Exception error) when (error is System.IO.IOException or UnauthorizedAccessException)
        { CursorText.Text = Loc.T("cs.export_impossible_verifiez_le_dossier"); }
    }
}

internal static class WindowExtensions
{
    /// <summary>Shows a window as a modal dialog of <paramref name="owner"/>.</summary>
    public static void ShowDialogOwned(this Window window, Window owner)
    {
        window.Owner = owner;
        window.ShowDialog();
    }
}

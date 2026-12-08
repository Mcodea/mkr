using Mkr.Core;
using System.Windows;
using System.Windows.Controls;

namespace Mkr.Desktop;

/// <summary>Read-only view of the trial event journal (ADR 0014): facts observed during acquisitions, one session at a time. Distinct from the audit journal; nothing here can alter an event.</summary>
public partial class TrialJournalWindow : Window
{
    private readonly CsvWorkspace _workspace;

    private sealed record SessionItem(Guid Id, string Text) { public override string ToString() => Text; }

    /// <summary>ToString carries every field so that assistive technology (and UI tests) can read a whole row; the technical kind is the tooltip.</summary>
    private sealed record Row(long Sequence, string At, string Label, string Detail, string Technical)
    {
        public override string ToString() => $"{Sequence} {At} {Label} {Detail}";
    }

    internal TrialJournalWindow(CsvWorkspace workspace)
    {
        InitializeComponent();
        _workspace = workspace;
        var sessions = workspace.TrialSessions();
        if (sessions.Count == 0)
        {
            VerifyStatus.Text = workspace.HasTrialJournal ? Loc.T("ui.aucune_session") : Loc.T("cs.journal_essai_indisponible");
            return;
        }
        Sessions.ItemsSource = sessions.Select(s => new SessionItem(s.Session, Loc.T("cs.session_n",
            s.Events[0].SourceTime.UtcDateTime.ToString("yyyy-MM-dd HH:mm:ss", System.Globalization.CultureInfo.InvariantCulture) + "Z", s.Session.ToString()[..8], s.Events.Count))).ToList();
        Sessions.SelectedIndex = Sessions.Items.Count - 1;
    }

    private void SessionChanged(object sender, SelectionChangedEventArgs args)
    {
        if (Sessions.SelectedItem is not SessionItem item) return;
        Entries.ItemsSource = _workspace.TrialSessions().First(s => s.Session == item.Id).Events
            .Select(e => new Row(e.Sequence, e.SourceTime.UtcDateTime.ToString("yyyy-MM-dd HH:mm:ss", System.Globalization.CultureInfo.InvariantCulture) + "Z",
                TrialEventText.Label(e.Kind), TrialEventText.Describe(e.Detail), e.Kind)).ToList();
        VerifyStatus.Text = "";
    }

    private void Verify(object sender, RoutedEventArgs args)
    {
        if (Sessions.SelectedItem is not SessionItem item) return;
        VerifyStatus.Text = _workspace.VerifyTrialSession(item.Id) switch
        {
            null => Loc.T("cs.journal_essai_indisponible"),
            { Intact: true } r => Loc.T("cs.session_chaine_intacte", r.Events, r.HeadHash),
            var r => Loc.T("cs.session_chaine_rompue", r!.FirstBrokenSequence, r.Events, r.Problem)
        };
    }
}

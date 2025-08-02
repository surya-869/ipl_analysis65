from ipl_analysis import team_report, season_report

def test_team_report_columns():
    expected_columns = {'Team', 'Total Matches', 'Wins', 'Win %', 'Top Player'}
    assert expected_columns.issubset(set(team_report.columns))

def test_season_report_columns():
    expected_columns = {'Season', 'Total Matches', 'Top Team', 'Wins'}
    assert expected_columns.issubset(set(season_report.columns))

def test_team_win_percentage():
    assert team_report['Win %'].between(0, 100).all()

def test_no_nulls_in_top_team():
    assert season_report['Top Team'].isnull().sum() == 0

def test_no_negative_matches():
    assert (team_report['Total Matches'] >= 0).all()
    assert (season_report['Total Matches'] >= 0).all()

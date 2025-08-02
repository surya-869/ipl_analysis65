import pandas as pd
import numpy as np
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import logging
import os

# ========== SETUP ==========
logging.basicConfig(filename='ipl_analysis.log', level=logging.INFO, format='%(asctime)s:%(levelname)s:%(message)s')
os.makedirs("plots", exist_ok=True)

# ========== DATABASE ==========
class IPLDataBaseError(Exception):
    pass

def create_connection():
    try:
        conn = sqlite3.connect("ipl.db")
        return conn
    except sqlite3.Error as e:
        logging.error(f"Database connection error: {e}")
        raise IPLDataBaseError("Unable to connect to database")

def load_data_to_db(conn):
    try:
        matches = pd.read_csv("matches.csv")
        deliveries = pd.read_csv("deliveries.csv")

        # Drop nulls
        matches.dropna(inplace=True)
        deliveries.dropna(inplace=True)

        matches.to_sql("matches", conn, if_exists="replace", index=False)
        deliveries.to_sql("deliveries", conn, if_exists="replace", index=False)

        logging.info("Data loaded into database successfully")
    except Exception as e:
        logging.error(f"Error loading data: {e}")
        raise IPLDataBaseError("Data load failed")

# ========== REPORT GENERATORS ==========
def generate_team_report(conn):
    query = """
    SELECT winner AS Team,
           COUNT(*) AS Wins
    FROM matches
    WHERE winner IS NOT NULL
    GROUP BY winner
    """
    wins_df = pd.read_sql(query, conn)

    total_matches = pd.read_sql("""
    SELECT team1 AS Team, COUNT(*) AS Matches_Played
    FROM matches
    GROUP BY team1
    """, conn)

    report = pd.merge(wins_df, total_matches, on='Team', how='inner')
    report['Win %'] = round((report['Wins'] / report['Matches_Played']) * 100, 2)
    return report

def generate_season_report(conn):
    query = """
    SELECT season AS Season, winner AS Team, COUNT(*) AS Wins
    FROM matches
    WHERE winner IS NOT NULL
    GROUP BY season, winner
    """
    df = pd.read_sql(query, conn)
    top_teams = df.sort_values("Wins", ascending=False).drop_duplicates("Season")
    top_teams.rename(columns={"Team": "Top Team"}, inplace=True)
    return top_teams

# ========== SQL QUERIES ==========
def run_sql_queries(conn):
    queries = [
        "SELECT DISTINCT season FROM matches", 
        "SELECT DISTINCT city FROM matches", 
        "SELECT bowler, SUM(extra_runs) AS Extras FROM deliveries GROUP BY bowler ORDER BY Extras DESC LIMIT 5", 
        "SELECT batsman, SUM(total_runs) AS Runs FROM deliveries GROUP BY batsman ORDER BY Runs DESC LIMIT 5", 
        "SELECT player_of_match, COUNT(*) AS Awards FROM matches GROUP BY player_of_match ORDER BY Awards DESC LIMIT 5", 
        "SELECT venue, COUNT(*) AS Matches_Hosted FROM matches GROUP BY venue ORDER BY Matches_Hosted DESC LIMIT 5", 
        "SELECT toss_winner, COUNT(*) AS Toss_Wins FROM matches GROUP BY toss_winner ORDER BY Toss_Wins DESC", 
        "SELECT batting_team, SUM(total_runs) AS Team_Runs FROM deliveries GROUP BY batting_team ORDER BY Team_Runs DESC LIMIT 5", 
        "SELECT match_id, SUM(total_runs) AS Total FROM deliveries GROUP BY match_id ORDER BY Total DESC LIMIT 5", 
        "SELECT batting_team, COUNT(DISTINCT match_id) AS Matches FROM deliveries GROUP BY batting_team ORDER BY Matches DESC"
    ]

    for q in queries:
        try:
            result = pd.read_sql(q, conn)
            print("\nQuery result:")
            print(result.head())
        except Exception as e:
            logging.error(f"Query failed: {e}")

# ========== VISUALIZATION ==========
def generate_visualizations(team_report, season_report):
    sns.set(style="whitegrid")
    plt.rcParams.update({'font.size': 10})

    # 1. Team-wise Win %
    plt.figure(figsize=(12, 6))
    sns.barplot(
        x='Team', 
        y='Win %', 
        hue='Team', 
        data=team_report.sort_values(by='Win %', ascending=False), 
        palette='viridis', 
        dodge=False,
        legend=False
    )
    plt.title('Team-wise Win Percentage')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("plots/team_win_percentage.png")
    plt.show()

    # 2. Season Top Team
    plt.figure(figsize=(12, 6))
    sns.barplot(
        x='Season', 
        y='Wins', 
        hue='Top Team', 
        data=season_report.sort_values(by='Season'), 
        palette='magma')
    plt.title('Top Team by Wins Each Season')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("plots/season_top_team.png")
    plt.show()

    # 3. Pie chart
    plt.figure(figsize=(8, 8))
    team_wins = team_report.set_index('Team')['Wins']
    team_wins.plot.pie(autopct='%1.1f%%', startangle=140, cmap='Set3')
    plt.title("Total Wins by Each Team")
    plt.ylabel("")
    plt.tight_layout()
    plt.savefig("plots/team_wins_piechart.png")
    plt.show()

    # 4. Matches played
    plt.figure(figsize=(10, 6))
    sns.barplot(
        y='Team', 
        x='Matches_Played', 
        data=team_report.sort_values(by='Matches_Played', ascending=True), 
        palette='coolwarm')
    plt.title("Total Matches Played by Each Team")
    plt.tight_layout()
    plt.savefig("plots/matches_played.png")
    plt.show()

# ========== MAIN MENU ==========
def main():
    conn = create_connection()
    load_data_to_db(conn)
    team_report = generate_team_report(conn)
    season_report = generate_season_report(conn)

    while True:
        print("\n==== IPL Performance Analysis ====")
        print("1. View Team Report")
        print("2. View Season Report")
        print("3. Generate Visualizations")
        print("4. Run SQL Queries")
        print("5. Export Reports to CSV")
        print("6. Show top 5 winning teams")
        print("7. Show top players with most awards")
        print("8. Show top venues")
        print("9. Show team with most matches")
        print("10. Exit")

        choice = input("Enter your choice (1-10): ")
        try:
            if choice == '1':
                print(team_report)
            elif choice == '2':
                print(season_report)
            elif choice == '3':
                generate_visualizations(team_report, season_report)
            elif choice == '4':
                run_sql_queries(conn)
            elif choice == '5':
                team_report.to_csv("team_report.csv", index=False)
                season_report.to_csv("season_report.csv", index=False)
                print("Reports saved as CSV")
            elif choice == '6':
                print(team_report.sort_values(by='Wins', ascending=False).head())
            elif choice == '7':
                query = "SELECT player_of_match, COUNT(*) AS Awards FROM matches GROUP BY player_of_match ORDER BY Awards DESC LIMIT 5"
                print(pd.read_sql(query, conn))
            elif choice == '8':
                query = "SELECT venue, COUNT(*) AS Matches_Hosted FROM matches GROUP BY venue ORDER BY Matches_Hosted DESC LIMIT 5"
                print(pd.read_sql(query, conn))
            elif choice == '9':
                print(team_report.sort_values(by='Matches_Played', ascending=False).head())
            elif choice == '10':
                print("Exiting analysis. Goodbye!")
                break
            else:
                print("Invalid option. Try again.")
        except Exception as e:
            logging.error(f"Menu action failed: {e}")
            print("An error occurred. Check logs for details.")

if __name__ == "__main__":
    main()
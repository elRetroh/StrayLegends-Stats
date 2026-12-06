// Navigation

const navButtons = document.querySelectorAll(".nav-button");
const pages = document.querySelectorAll(".page-content");

navButtons.forEach(button => {
    button.addEventListener("click", () => {

        const selectedPage = button.dataset.page;

        navButtons.forEach(btn => btn.classList.remove("active"));
        button.classList.add("active");

        pages.forEach(page => page.classList.remove("active"));
        document.getElementById(selectedPage).classList.add("active");

    });
});


// Hamburger Menu

const menuButton = document.getElementById("menuButton");
const menuDropdown = document.getElementById("menuDropdown");

menuButton.addEventListener("click", () => {
    menuDropdown.classList.toggle("show");
});


// Dashboard Data




// Update Dashboard

// Update Dashboard using real player data

function updateDashboard() {

    // Count the players
    const totalMembers = players.length;

    // Calculate combined ATK
    const totalATK = players.reduce(
        (total, player) => total + (player.totalAtk || 0),
        0
    );

    // Calculate average ATK
    const avgATK = totalMembers > 0
        ? Math.round(totalATK / totalMembers)
        : 0;

    // Calculate combined Relic Cores
    const totalRelicCores = players.reduce(
        (total, player) => total + (player.relicCore || 0),
        0
    );

    // Update the dashboard cards
    document.getElementById("totalMembers").textContent =
        totalMembers;

    document.getElementById("totalATK").textContent =
        totalATK.toLocaleString();

    document.getElementById("avgATK").textContent =
        avgATK.toLocaleString();

    document.getElementById("totalRelicCores").textContent =
        totalRelicCores.toLocaleString();

}


async function loadStatsPlayers() {
    try {
        const rosterResponse = await fetch("Data/clan/clan_roster.json");

        if (!rosterResponse.ok) {
            throw new Error(`Could not load clan roster: ${rosterResponse.status}`);
        }

        const rosterData = await rosterResponse.json();

        players = await Promise.all(
            rosterData.players.map(async rosterPlayer => {
                const playerId = rosterPlayer.PlayerID;

                try {
                    const response = await fetch(`Data/player/${playerId}.json`);

                    if (!response.ok) {
                        console.warn(`No decoded profile found for player ${playerId}`);
                        return {
                            name: rosterPlayer.Player,
                            playerId,
                            totalAtk: rosterPlayer.ATK ?? 0,
                            relicCore: 0,
                            transmuteCore: 0,
                            resoChip: 0,
                            awakeningCore: 0,
                            awakeningCoreHigh: 0
                        };
                    }

                    const stats = await response.json();

                    return {
                        name: stats.name || rosterPlayer.Player,
                        playerId: stats.player_id ?? playerId,
                        totalAtk: stats.atk ?? rosterPlayer.ATK ?? 0,
                        relicCore: stats.relic_total ?? 0,
                        transmuteCore: stats.transmute_total ?? 0,
                        resoChip: stats.reso?.reso_chips ?? 0,
                        awakeningCore: stats.awakening?.awakening_cores_low ?? 0,
                        awakeningCoreHigh: stats.awakening?.awakening_cores_high ?? 0
                    };
                } catch (error) {
                    console.warn(`Could not load profile for player ${playerId}:`, error);

                    return {
                        name: rosterPlayer.Player,
                        playerId,
                        totalAtk: rosterPlayer.ATK ?? 0,
                        relicCore: 0,
                        transmuteCore: 0,
                        resoChip: 0,
                        awakeningCore: 0,
                        awakeningCoreHigh: 0
                    };
                }
            })
        );

        updateDashboard();
        renderPlayerTable();

    } catch (error) {
        console.error("Error loading Stats players:", error);
    }
}


// Player Table

let currentSort = "totalAtk";
let sortDescending = true;

function renderPlayerTable() {
    const tableBody = document.getElementById("playerTableBody");

    const search = document.getElementById("playerSearch")
        .value.toLowerCase();

    const filteredPlayers = players
        .filter(player => player.name.toLowerCase().includes(search))
        .sort((a, b) => {
            const valueA = a[currentSort];
            const valueB = b[currentSort];

            if (typeof valueA === "string") {
                return sortDescending
                    ? valueB.localeCompare(valueA)
                    : valueA.localeCompare(valueB);
            }

            return sortDescending
                ? valueB - valueA
                : valueA - valueB;
        });

    tableBody.innerHTML = "";

    filteredPlayers.forEach(player => {
        const row = document.createElement("tr");

        row.innerHTML = `
            <td class="player-name" title="Player ID: ${player.playerId}">${player.name}</td>
            <td>${player.totalAtk.toLocaleString()}</td>
            <td>${player.relicCore}</td>
            <td>${player.transmuteCore}</td>
            <td>${player.resoChip}</td>
            <td>${player.awakeningCore}–${player.awakeningCoreHigh}</td>
        `;

        tableBody.appendChild(row);
    });
}

//This loads the cx player data from the Json file
async function loadCXPlayers() {

    const tableBody = document.getElementById("cx-table-body");

    try {

        // Retrieve the player data
        const response = await fetch("data/cx/current.json");

        if (!response.ok) {
            throw new Error("Could not load CX player data.");
        }

        // Convert the response into JavaScript data
        const players = await response.json();

        // Clear the loading message
        tableBody.innerHTML = "";

        // Create a row for each player
        players.forEach(player => {

            const row = document.createElement("tr");

            const rankCell = document.createElement("td");
            rankCell.textContent = player.rank;

            const nameCell = document.createElement("td");
            nameCell.textContent = player.name;

            const scoreCell = document.createElement("td");
            scoreCell.textContent = player.cx_score.toLocaleString();

            row.appendChild(rankCell);
            row.appendChild(nameCell);
            row.appendChild(scoreCell);

            tableBody.appendChild(row);

        });

    } catch (error) {

        console.error("CX Leaderboard Error:", error);

        tableBody.innerHTML = `
            <tr>
                <td colspan="3">Unable to load player data.</td>
            </tr>
        `;

    }

}

//This loads the lme player data from the Json file
async function loadLMEPlayers() {

    const tableBody = document.getElementById("lme-table-body");

    try {

        // Load the current leaderboard
        const response = await fetch("Data/lme/current.json");

        if (!response.ok) {
            throw new Error("Could not load LME player data.");
        }

        const players = await response.json();

        // Load the last updated timestamp
        const timestampResponse = await fetch("Data/lme/last_updated.json");

        if (timestampResponse.ok) {
            const timestampData = await timestampResponse.json();

            const updatedDate = new Date(timestampData.last_updated);

            document.getElementById("lme-last-updated").textContent =
                "Last updated: " +
                updatedDate.toLocaleString([], {
                    dateStyle: "medium",
                    timeStyle: "short"
                });
        }

        // Load the list of weekly snapshots
        let historyFiles = [];

        try {
            const historyResponse = await fetch("Data/lme/history/index.json");

            if (historyResponse.ok) {
                historyFiles = await historyResponse.json();
            }
        } catch (error) {
            console.warn("Could not load LME history index:", error);
        }

        // Find the Wednesday date for the current week
        const today = new Date();
        const currentWednesday = new Date(today);
        const daysUntilWednesday = (3 - today.getDay() + 7) % 7;

        currentWednesday.setDate(today.getDate() + daysUntilWednesday);

        const currentWednesdayDate = [
            currentWednesday.getFullYear(),
            String(currentWednesday.getMonth() + 1).padStart(2, "0"),
            String(currentWednesday.getDate()).padStart(2, "0")
        ].join("-");

        // If this week's Wednesday snapshot exists, exclude it from comparison
        if (historyFiles.length > 0 &&
            historyFiles[0].startsWith(currentWednesdayDate)) {
            historyFiles = historyFiles.slice(1);
        }

        // Use only the three most recent previous weekly snapshots
        const previousSnapshotFiles = historyFiles.slice(0, 3);

        // Load the previous weekly leaderboards
        const previousSnapshots = await Promise.all(
            previousSnapshotFiles.map(async fileName => {
                const historyResponse = await fetch(
                    `data/lme/history/${fileName}`
                );

                if (!historyResponse.ok) {
                    throw new Error(`Could not load history file: ${fileName}`);
                }

                return historyResponse.json();
            })
        );

        // Build a map of each player's highest score in previous snapshots
        const previousHighScores = new Map();

        previousSnapshots.forEach(snapshot => {
            snapshot.forEach(player => {
                const existingHigh = previousHighScores.get(player.player_id);

                if (existingHigh === undefined ||
                    player.lme_score > existingHigh) {
                    previousHighScores.set(player.player_id, player.lme_score);
                }
            });
        });

        // Current top 30 and previous week's top 30
        const currentTop30 = players.slice(0, 30);
        const previousWeekTop30 = previousSnapshots[0]
            ? previousSnapshots[0].slice(0, 30)
            : [];

        const currentTop30Total = currentTop30.reduce(
            (total, player) => total + (player.lme_score || 0),
            0
        );

        const previousWeekTop30Total = previousWeekTop30.reduce(
            (total, player) => total + (player.lme_score || 0),
            0
        );

        const currentTop30Average = currentTop30.length > 0
            ? Math.round(currentTop30Total / currentTop30.length)
            : 0;

        const top30NetIncrease = previousWeekTop30.length > 0
            ? currentTop30Total - previousWeekTop30Total
            : null;

        // Update KPI cards
        document.getElementById("lme-top30-total").textContent =
            currentTop30Total.toLocaleString();

        document.getElementById("lme-top30-average").textContent =
            currentTop30Average.toLocaleString();

        document.getElementById("lme-top30-increase").textContent =
            top30NetIncrease === null
                ? "—"
                : `${top30NetIncrease > 0 ? "+" : ""}${top30NetIncrease.toLocaleString()}`;

        // Find the five largest positive player increases.
        // Each player's baseline is their highest score across the previous snapshots.
        const top5IncreasedPlayers = players
            .map(player => {
                const previousHigh = previousHighScores.get(player.player_id);

                return {
                    name: player.name,
                    currentScore: player.lme_score,
                    increase: previousHigh === undefined || previousHigh <= 0
                        ? 0
                        : player.lme_score - previousHigh
                };
            })
            .filter(player => player.increase > 0)
            .sort((a, b) => b.increase - a.increase)
            .slice(0, 5);

        // Render the Top 5 Increased Players table
        const increasedTableBody =
            document.getElementById("lme-increased-table-body");

        increasedTableBody.innerHTML = "";

        if (top5IncreasedPlayers.length === 0) {
            increasedTableBody.innerHTML = `
                <tr>
                    <td colspan="3">No positive increases found.</td>
                </tr>
            `;
        } else {
            top5IncreasedPlayers.forEach(player => {
                const row = document.createElement("tr");

                row.innerHTML = `
                    <td>${player.name}</td>
                    <td>${player.currentScore.toLocaleString()}</td>
                    <td class="growth-positive">+${player.increase.toLocaleString()}</td>
                `;

                increasedTableBody.appendChild(row);
            });
        }

        // Clear the loading message
        tableBody.innerHTML = "";

        // Create a row for each player
        players.forEach(player => {

            const row = document.createElement("tr");

            const rankCell = document.createElement("td");
            rankCell.textContent = player.rank;

            const nameCell = document.createElement("td");
            nameCell.textContent = player.name;

            const scoreCell = document.createElement("td");

            const currentScore = player.lme_score;
            const previousHigh = previousHighScores.get(player.player_id);

            scoreCell.textContent = currentScore.toLocaleString();

            if (previousHigh !== undefined && previousHigh > 0) {

                const growth = currentScore - previousHigh;

                const growthSpan = document.createElement("span");
                growthSpan.textContent = ` (${growth > 0 ? "+" : ""}${growth.toLocaleString()})`;

                if (growth > 0) {
                    growthSpan.className = "growth-positive";
                } else if (growth < 0) {
                    growthSpan.className = "growth-negative";
                } else {
                    growthSpan.className = "growth-neutral";
                }

                scoreCell.appendChild(growthSpan);

            } else {
                scoreCell.appendChild(document.createTextNode(" (—)"));
            }

            row.appendChild(rankCell);
            row.appendChild(nameCell);
            row.appendChild(scoreCell);

            tableBody.appendChild(row);

        });

    } catch (error) {

        console.error("LME Leaderboard Error:", error);

        tableBody.innerHTML = `
            <tr>
                <td colspan="3">Unable to load player data.</td>
            </tr>
        `;

    }

}

// Download the entire LME section as an image
document.getElementById("lme-image-button").addEventListener("click", async () => {
    const lmeSection = document.getElementById("lme");
    const button = document.getElementById("lme-image-button");

    if (!lmeSection || lmeSection.querySelectorAll("#lme-table-body tr").length === 0) {
        alert("The LME section has not loaded yet.");
        return;
    }

    button.disabled = true;
    button.textContent = "Creating image...";

    try {
        const canvas = await html2canvas(lmeSection, {
            backgroundColor: "#191c23",
            scale: 2
        });

        const link = document.createElement("a");
        link.download = "lme-leaderboard.png";
        link.href = canvas.toDataURL("image/png");
        link.click();
    } catch (error) {
        console.error("Could not create LME image:", error);
        alert("Could not create the image. Please try again.");
    } finally {
        button.disabled = false;
        button.textContent = "Download LME Image";
    }
});


// Column Sorting

document.querySelectorAll(".player-table th").forEach(header => {

    header.addEventListener("click", () => {

        const selectedSort = header.dataset.sort;

        if (currentSort === selectedSort) {
            sortDescending = !sortDescending;
        } else {
            currentSort = selectedSort;
            sortDescending = selectedSort !== "name";
        }

        renderPlayerTable();

    });

});


// Search

document.getElementById("playerSearch")
    .addEventListener("input", renderPlayerTable);


// Initialize

loadStatsPlayers();
loadCXPlayers();
loadLMEPlayers();
# F14.3 Database Schema Report
- `player_match_participations`: FKs to `players.player_id` and `matches.match_id`, `UniqueConstraint("player_id", "match_id")`, `started`, `minutes_played`, `position`, `shirt_number`.
- `match_events`: FKs to `matches.match_id` and `players.player_id`, `event_type`, `timestamp_sec`, `provenance`, `source`.

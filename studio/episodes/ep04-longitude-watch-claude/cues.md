# Sound cues - The Watch That Proved Isaac Newton Wrong

<!-- frame = global frame (30 fps, same numbers as shots.json). file = path under studio/assets/sfx, or a music cue:
     music:drop N [DEPTH]  silence for N frames starting at `frame` (DEPTH linear gain, 0 = true silence; default
                           episode.json music_drop_depth else 0.12; 6 f fade out ending at `frame`, 10 f fade in after).
                           Bare `music:drop` = legacy 20 f at 0.12x without fades.
     music:swell N +dB     eased ramp over N frames to +dB above the bed (e.g. `music:swell 60 +4`), held until the next
                           music:swell cue or the end (`music:swell 30 0` returns to the bed).
     music:resolve         marker only.
     Voice ducking (-7 dB under words, attack 4 f / release 10 f, bed only in gaps >= 8 f) comes from episode.json
     "duck_db": -7; "music_start_s" aligns the track's final cadence to the last frame (tail fade becomes 6 f).
     gain_db applies to SFX only. -->

| frame | file | gain_db | note |
|-------|------|---------|------|
| 0 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 6 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 12 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 18 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 24 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 30 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 36 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 42 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 48 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 54 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 60 | metalClick.ogg | -20 | seconds hand step in the frame-1 ECU (row 01) |
| 164 | sfx100v2_loop_water_02.ogg | -24 | storm sea bed under rows 04-08 (8.7 s, ends f426 on the deck at sea) |
| 234 | creak2.ogg | -10 | hull strains as she drives at the stacks on "struck" (row 07) |
| 247 | sfx100v2_air_02.ogg | -10 | storm gust heeling her onto the rock (row 07); whoosh 1 of max 2 |
| 263 | sfx100v2_wood_hit_02.ogg | -6 | bow strikes the stack on "rocks" (row 08, shake +2 = f369) |
| 265 | splash_01.ogg | -8 | spray bursts over the bow (row 08) |
| 273 | creak1.ogg | -10 | hull grinds on the granite (row 08) |
| 401 | creak3.ogg | -10 | she heels over among the stacks (row 10) |
| 425 | splash_02.ogg | -10 | she settles and sinks (row 10) |
| 570 | sfx100v2_footstep_wood_01.ogg | -16 | Harrison walks in to his bench (row 13, walk +4 over 34) |
| 582 | sfx100v2_footstep_wood_02.ogg | -16 |  |
| 594 | sfx100v2_footstep_wood_03.ogg | -16 |  |
| 820 | metalLatch.ogg | -12 | back lid unlatches and swings open (row 17, open from +4) |
| 825 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 831 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 837 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 843 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 849 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 855 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 861 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 867 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 873 | metalClick.ogg | -20 | balance beat / seconds step, movement in CU (row 17) |
| 879 | sfx100v2_loop_water_01.ogg | -24 | day sea under rows 18-19 (6.4 s, ends f1175 on the deck at sea) |
| 1059 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1065 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1071 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1077 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1083 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1089 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1095 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1101 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1107 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1113 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1119 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1125 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1131 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1137 | metalClick.ogg | -20 | seconds hand step, watch ECU in William's hand (row 21) |
| 1157 | music:drop 116 0 |  | true silence 1262-1378 under "refused" -> "trials" (v2: frames shifted) |
| 1161 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1167 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1173 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1179 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1185 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1191 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1197 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1203 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1209 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1212 | paper_01.ogg | -12 | the chairman's palm slaps down on the baize on "luck" (row 23) |
| 1215 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1221 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1227 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1233 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1239 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1245 | metalClick.ogg | -20 | the watch ticking alone on the table in the silence (rows 22-23) |
| 1251 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1257 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1263 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1269 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1275 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1281 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1287 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1293 | metalClick.ogg | -16 | seconds hand step in the silent ECU on the watch (row 24) |
| 1429 | music:swell 60 +4 |  | payoff swell on "Cook", held to the end |
| 1644 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1650 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1656 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1662 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1668 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1674 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1680 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1686 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1692 | metalClick.ogg | -20 | seconds hand step in the museum ECU (row 33) |
| 1698 | metalClick.ogg | -18 | final tick: last seconds-hand step inside the episode (the next step would be f2040), on the cadence |

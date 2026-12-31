# Maps: notes (maps agent)

Files: `src/dracula/maps.tsx` (exports `mapRows` for s10 s18 s26 s56 s60, `mapOverlays` for s35), `mapdata.ts` (places, routes, credits), `mapkit.tsx` (stage, camera, figures), `mapsPreview.tsx` (preview entry, not in the film).
Pictures: `public/dracula/maps/` (about 14 MB), baked by `maps_src/` (`tiles.py`, `rivers.py`, `bake.py`; `shots.mjs` makes stills and low previews). Contact sheet: `review/sheet_maps.png`.

## One idea and one camera per map
| Row | Idea | Camera | Light |
|---|---|---|---|
| s10 | a claim (dotted crown) becomes a crown, then is knocked off | low, looking north to the mountains, slow push | summer day |
| s18 | names on the far bank burn and go dark, west to east | flat travel down the frozen river | winter dusk |
| s26 | how many? one figure = 1,000 men | close on the boats, then pulls back once | hazy day |
| s56 | the red line shrinks home, Wallachia is left alone in light | high, almost still | day to dark |
| s60 | districts turn, a few at a time | flat political plan, almost still | dimmed map, strong colours |

## Film frames of events, for sound (writing and numbers are silent)
| Film frame | Row | What is seen |
|---|---|---|
| 3190-3273 | s10 | a rider and a column walk north over the Danube |
| 3277 | s10 | crown lands on the rider |
| 3362-3386 | s10 | crown wobbles |
| 3386 | s10 | crown knocked away, spins off to the right, gone by 3413 |
| 5735-5810 | s18 | seven bands of riders cross the ice with torches (hooves on ice, distant) |
| 5796, 5805, 5814, 5823, 5831, 5840, 5849, 5858 | s18 | eight places catch fire, left to right (Rahova, the first, burns in the picture and its name can be read until about 5820). A soft low whoosh or wind, no crackle |
| 5886 | s18 | the letter appears; moves north 5909-5961 (silent) |
| 7609-7750 | s26 | boats going to and fro, marching column; the walk goes on to 7924, smaller |
| 7819 | s26 | paper slip with the old writers' numbers |
| 7838 / 7874 / 7888 | s26 | Vlad's riders: faint / 20 / 10 more, paler |
| 16373-16498 | s56 | the column marches home |
| 16488 | s56 | Adrianople lights up |
| 16611-16658 | s56 | everything but Wallachia goes dark (music, no effect) |
| 17442 17466 17481 17540 17574 17582 17643 17675 17715 17739 17771 17791 17805 17819 17863 17871 17874 | s60 | one district changes at each |
| 17765-17864 | s60 | three small columns march inland |
| 17815, 17826, 17837 | s60 | three small clashes, dust only, nobody falls |
| 17870 | s60 | the crown lands again: same sound as 3277 |
| 10110-10122, 10200-10226, 10254 / 10259 / 10264 | s35 | outlines and labels appear with the red tents, the ring, and ministers A / B / C (same frames as the lights in notes_camp.md) |

## s35 labels
Numbers come from "s35 plan for the maps agent" in `review/notes_camp.md`. Change only `S35_PLAN` in `maps.tsx`: positions are camp metres, and the camera heights (530 to 512) and ease are the same as in `shots_camp.py`, so outlines, leaders and text blocks follow the push. If the camp agent changes the camera or the light frames, change the same numbers there. Minister D is above the frame, so he has no label.

## What is certain and what is not
- **s18.** The names come from the list sent with Vlad's letter (Bogdan 1896 pp. 81-82; Andreescu 2015 p. 111). Filled dot: Nicopolis, Batin, Marotin, Silistra. Open circle: Rahova, Gigen, Svishtov, Tutrakan, where Bogdan puts a question mark. Bogdan writes "probably" for Silistra; Andreescu gives it plainly. Giurgiu and Turnu are on the list too, but on the near bank, so they are left out of "the far bank". The west-to-east order and the river crossing points are ours.
- **Where the letter was written is disputed:** Bogdan reads Giurgiu (with a question mark), Andreescu says Bucharest. So the map names no place, and s18-s20 should not either.
- **s26.** The first march is simplified. "100,000+" covers "or more" (Andreescu goes up to 120,000). The old writers' range is Doukas 150,000 to Tursun Beg 300,000.
- **s56.** The way home is simplified; only Adrianople, 11 July, is firm. Vlad's place on the map is not a claim.
- **s60.** The district shapes and their order are invented, and the screen says "Districts and their order: illustration only". Radu's post is "on the border"; the spot is not recorded.
- Wallachia's outline is simplified. Danube arms and islands are today's. Woods are decoration. No modern borders are shown.

## Credits (please copy into description.txt)
- Elevation: Terrain Tiles (Mapzen, AWS Open Data): SRTM and GMTED2010 courtesy of the U.S. Geological Survey; ETOPO1, NOAA; EU-DEM, produced using Copernicus data and information funded by the European Union.
- Water: Global Surface Water, source: EC JRC/Google (Pekel et al., Nature, 2016).
- Rivers: (c) OpenStreetMap contributors, ODbL, openstreetmap.org/copyright.

# Task for Antigravity: make the LF04 YouTube thumbnail with Nano Banana

You are making the thumbnail for a finished history film on the YouTube channel Unburied.

- **Film title:** Dracula Went to Kill the Sultan. He Found the Wrong Tent.
- **Story:** In June 1462, the real Dracula (Prince Vlad of Wallachia) rode into the Ottoman camp at night to kill Sultan Mehmed II.
- **Goal:** someone scrolling on a phone must stop and think "what happens next?" Two faces, one blade, one second to understand it.

Work folder (everything goes here):
`C:\Users\riyan\unburied-studio\studio\longform\lf04-dracula-night-attack-1462-claude\thumbnail_agy\`

## Step 1. Look at the reference
Open this picture and give it to Nano Banana as the reference image, for the **composition and costumes only**:
`C:\Users\riyan\unburied-studio\studio\longform\lf04-dracula-night-attack-1462-claude\review\thumb\behind.png`

Keep: Dracula behind on the left with the sword raised, the sultan in front on the right, the red and gold tent.
Improve: real skin, real cloth, strong emotion, cinematic light. The new picture must not look like a 3D cartoon.

## Step 2. Generate three pictures, 16:9, highest resolution, WITHOUT any text

### Prompt A: "Behind you" (the main idea)
> Cinematic, ultra-detailed, photorealistic historical epic movie still, 16:9. Night, inside a luxurious red and gold Ottoman royal tent in 1462. In the right foreground, close to the camera, chest up: Sultan Mehmed II, about 30 years old, large white wrapped turban with a small red cap on top, dark brown beard, hooked nose, deep blue silk kaftan with gold trim. He faces the camera, frozen in fear, eyes very wide and sliding sideways toward the man behind him, lips slightly parted. Behind him on the left, stepping out of black shadow: Vlad Dracula, prince of Wallachia, about 31, lean hard face, long wavy black hair, thick black moustache, large piercing green eyes, red velvet cap with a dark fur band, dark cloak over chainmail. He stares at the sultan with cold rage and raises a long curved steel sabre high above them both. The bright blade crosses the picture above both heads, touching nobody. Warm torchlight from below on Dracula's face, cold blue rim light on his hair and shoulders, dark red background, floating sparks, shallow depth of field, very high contrast. Both faces large, sharp and clearly lit, readable at phone size. The top quarter of the picture is dark, simple and empty, left free for a title. No text, no letters, no blood, no wounds.

### Prompt B: "The face"
> Cinematic, ultra-detailed, photorealistic historical epic movie still, 16:9. Extreme close-up on the left half: the face of Vlad Dracula, prince of Wallachia in 1462, about 31, lean, long wavy black hair, thick black moustache, piercing green eyes locked on his target, red velvet cap with a dark fur band. He holds a shining curved sabre upright beside his face, and torch fire reflects in the steel. On the right, smaller and further back but clearly lit: Sultan Mehmed II in a large white turban and a deep blue and gold kaftan, sitting up in bed inside a glowing red and gold tent, one hand raised, eyes wide with shock. Orange firelight against cold blue moonlight, deep black shadows, floating sparks, very high contrast. The top quarter is dark and empty for a title. No text, no letters, no blood, no wounds.

### Prompt C: "The shadow"
> Cinematic, ultra-detailed, photorealistic historical epic movie still, 16:9. Inside a red and gold Ottoman royal tent at night, 1462. On the right, close to the camera, chest up and brightly lit by one oil lamp: Sultan Mehmed II, about 30, large white turban, dark brown beard, deep blue and gold kaftan, eyes wide with terror, looking sideways. Behind him on the glowing red tent wall stands the gigantic, sharp black shadow of a long-haired man in a cloak, raising a curved sabre above the sultan. The shadow fills the left two thirds of the picture. Dramatic warm light, deep blacks, very high contrast, simple background. The top quarter is dark and empty for a title. No text, no letters, no blood, no wounds.

Save them as `a_clean.png`, `b_clean.png` and `c_clean.png` in the work folder.

## Step 3. Check each picture, and fix or regenerate it if anything is wrong
- [ ] Hands have five fingers, and the sword hand really holds the handle.
- [ ] One sword, one straight handle, one smooth curved blade. It cuts nobody.
- [ ] Both men look in the right direction: the sultan's eyes slide toward Dracula, and Dracula looks at the sultan.
- [ ] Dracula is a real medieval prince. No fangs, no vampire cape, no red eyes, no pale vampire skin, and he does not look like any film actor.
- [ ] No writing anywhere, and no imitation Arabic letters on the cloth or clothes.
- [ ] No blood, wounds, bodies or stakes. The sultan is shown with dignity: afraid, never ridiculous.
- [ ] No modern objects.

When you fix something, use an edit prompt that names WHERE, the PROBLEM, the CHANGE, and what to KEEP.

## Step 4. Add the words with Python, not with Nano Banana (so that the spelling is always right)
- Python: `C:\Users\riyan\unburied-studio\studio\.venv\Scripts\python.exe`
- Font: `C:\Windows\Fonts\ariblk.ttf`
- Words: **DRACULA** in bright red `(255, 52, 36)` and **WAS REAL** in cream `(255, 248, 232)`, on one line in the empty top part.
- The line is about 90% of the picture's width, with a thick dark outline and a soft dark shadow. It must never be cut off at the sides or cover a face.
- Keep the bottom right corner free, because YouTube puts the video length there.
- Final size: exactly 1280x720 PNG, under 1.8 MB.
- You may copy ideas from `make_thumbnail.py` in the episode folder, but do not change that file.

Save `thumb_a.png`, `thumb_b.png` and `thumb_c.png` in the work folder.

## Step 5. Test at phone size
Make `sheet.png` in the work folder: the three thumbnails at 640x360, and again at 160x90 below. At 160x90 you must still see two people, the danger, and the words. If you cannot, make the faces larger and the background simpler.

Then tell Reyan which one is best and why, with the full file paths. Reyan makes the final choice.

## Do not
- Do not change, move or delete any file outside the work folder. The film is being rendered from this episode folder right now.
- Do not start Blender, Remotion or any heavy job.
- Do not commit, push, upload or publish anything.
- Do not print or save any API key.

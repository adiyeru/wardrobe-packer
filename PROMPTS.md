# Main prompts

I worked with Claude in Hebrew. These are the main requests, shortened and translated.

1. **The idea.** A tool that gets photos of my wardrobe, a destination, the time of year and the character of the trip. It loads the forecast and recommends what to wear by the hour and what to pack, in the style of the 02ws weather site. How hard is it, and how much of it can work offline?
2. **Tags and research.** Sort clothes into categories, such as sweater, scarf, coat or fleece, windproof or not, rainproof or not. Search for blogs and Git projects about matching clothes. Support different kinds of trips and several destinations in one trip.
3. **Specification.** Let's define the full specification thoroughly, with a work plan, before building anything.
4. **How often to wear things.** In a small bag, tops twice and trousers four times. In larger bags, tops once and trousers twice.
5. **The test trip.** Florence and Milan at the end of January. I get cold quickly and I get hot quickly. Fleece in the city only if there is no alternative.
6. **The screen.** The packing list next to what to wear each day. Three parts of the day (8 to 12, 12 to 18, 18 to 24), with hourly details on a click. For each part, the specific combination from photos of my own clothes, next to a general recommendation. One suggestion with a button to swap it, using only what is already packed.
7. **The wardrobe table.** I take photos, the AI suggests the details and I correct them. Remove the photo backgrounds automatically.
8. **The trip form.** Tick common activities. Search what people usually do on vacation, such as walking tours, restaurants, shows, museums, day trips, hikes, markets, sales and cafés.
9. **The README.** Make it more detailed, look for inspiration online, and expand "Plan your own trip".
10. **The code.** After I approved the README, Claude generated the code from it.

## What changed after the code was running

- The first packing list was so small that **Swap** had nothing left to offer. It can now also trade outfits between two days, or suggest wearing something one more time.
- The first version suggested boots on a hot day and dresses too often. The rules were adjusted.
- After a hike or a day at the beach, the evening now gets its own fresh outfit.
- Another student suggested three activities: a bike tour, a winery and a very fancy restaurant. Each one got its own clothing rules and tests.
- Trying a real wardrobe of more than 100 items showed two weak spots: only the first sweaters in the table were considered, and most outfits were black. Both were fixed.
- A second reviewer could not find where to load the wardrobe file. The page now has a "How to add my wardrobe" button, and it opens by itself when there is no file yet.
- Then an upload button for the table and photos together. It checks the table before it changes anything, and keeps the previous table as a backup.
- A suitcase size: tops worn once, trousers, dresses and thermal tops twice, with evening shoes, less repetition and a spare outfit. The extra-large size was left for later.
- The days in "What to wear" became a carousel, one day at a time, with arrows next to the heading.

- Changes after a second review: open the example plan without showing the form first, remove the "Wardrobe" word from the toolbar (kept for screen readers), and move "Missing from your wardrobe" to the top of the plan. A trips list and tabs went on the planned list.

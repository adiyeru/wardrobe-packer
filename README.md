# Wardrobe Packer

**Pack less, and always know what to wear.** Wardrobe Packer looks at your own clothes, your travel plans and the weather. It shows what to pack next to what to wear each day, in photos of things you already own.

![The example trip: a packing list next to the outfits for each part of the day](docs/screenshot.png)

## Contents

- [Input and output in short](#input-and-output-in-short)
- [Why I made this](#why-i-made-this)
- [What you get](#what-you-get)
- [Quick start](#quick-start)
- [Plan your own trip](#plan-your-own-trip)
- [Example trips](#example-trips)
- [Use your own wardrobe](#use-your-own-wardrobe)
- [How it decides](#how-it-decides)
- [Limits and next steps](#limits-and-next-steps)
- [Questions and problems](#questions-and-problems)
- [For developers](#for-developers)
- [Use of AI](#use-of-ai)
- [Credits](#credits)
- [About](#about)

## Input and output in short

| | |
| --- | --- |
| **Input: your wardrobe** | A table (CSV) with one row per item, and a photo of each item if you have one |
| **Input: your trip** | A form on the page: places, dates, activities and a few questions about you |
| **Loaded for you** | The weather in each place |
| **Output** | A packing list and an outfit for each morning, afternoon and evening, on one page in your browser |

## Why I made this

Packing means answering many questions at once. How cold will it be in the evening? Will it rain on the day of the hike? Is there a nice dinner? Will these shoes survive a full day of walking?

Wardrobe apps suggest outfits for today, and packing apps write general lists such as "3 shirts". This app connects the two. It chooses **which** of your shirts to take, and tells you **when** to wear each one.

## What you get

One page with two parts, side by side.

### What to pack

Clothes, shoes and accessories. Each general need appears next to photos of the items that cover it:

| You need | From your wardrobe |
| --- | --- |
| One warm coat | Black wool coat |
| Two warm layers | Thick cream sweater, mustard cardigan |
| Shoes for a full day of walking | White sneakers |
| Waterproof shoes | **Missing:** nothing in your wardrobe fits |

If something you need isn't in your wardrobe, a red **Missing from your wardrobe** box appears at the top of the plan, above both lists, so you see it first. You can tick items while you pack. Underwear, socks, sleepwear and toiletries appear as a short general list without photos.

### What to wear

The days are shown one at a time. Move between them with the arrows next to the heading, or with the left and right arrow keys on your keyboard. Each day has three parts: morning (8:00 to 12:00), afternoon (12:00 to 18:00) and evening (18:00 to 24:00). Each part shows a general recommendation, the full outfit from hat to shoes, and one or two sentences that explain it. This is one day from the example trip:

| Thursday 28 January, Milan | Feels like | General recommendation | From the wardrobe | Why |
| --- | --- | --- | --- | --- |
| Morning: city day | -2 °C | Thermal top, top with sleeves, two warm layers, a warm coat, hat, scarf and gloves | Striped top, black jeans, thick cream sweater, navy thin sweater, black wool coat, black ankle boots and more | A cold start, with layers that come off indoors |
| Afternoon: city day | 4 °C | The same, with one warm layer | The same, without the thick cream sweater | Take off: Thick cream sweater |
| Evening: restaurant | 0 °C | Top with sleeves, two warm layers, a warm coat, hat, scarf and gloves | Cream silk blouse, black jeans, both sweaters, black wool coat, black ankle boots, small black bag and more | Something dressier for the restaurant. It may feel a little cool |

In each part you can also:

- **Open "Hour by hour"** to see temperature, rain and wind, when there is a real forecast.
- **Swap** the outfit. The app offers another one, using only items that are already on your packing list. Sometimes it trades outfits between two days, and it tells you when it does. Your packing list does not change.

## Quick start

You need [Python](https://www.python.org/downloads/) 3.11 or newer and [Git](https://git-scm.com/downloads). You do not need an account, an API key or any knowledge of Python.

**1. Download the project**

```
git clone https://github.com/adiyeru/wardrobe-packer.git
cd wardrobe-packer
```

**2. Install what it needs**

```
python -m pip install -r requirements.txt
```

**3. Start the app**

```
python app.py
```

**4. Open http://127.0.0.1:5000 and click "Load example"**

You will see a winter trip to Florence and Milan. The example includes a wardrobe and made-up weather, close to the January averages, so it works without internet. To stop the app, press `Ctrl+C` in the terminal.

## Plan your own trip

Click **New trip** and fill in the form. **Only step 1 is required.** Everything else has a default that you can leave as it is.

```mermaid
flowchart LR
    A[Where, when and what] --> B[Day by day]
    B --> C[About you]
    C --> D[Your bag]
    D --> E[Packing list and outfits]
```

### Step 1: Where, when and what

| Field | What to fill in | Default |
| --- | --- | --- |
| Place | A city or town. Choose the right one from the suggestions | Required |
| Arrive, leave | Dates | Required |
| Getting there | Plane, train, bus or car | Plane |
| Add a place | Up to 5 places in one trip, in the order you visit them | One place |

On the day you arrive, the app suggests something comfortable. Unless you travel by car, it also marks your bulkiest coat and shoes with **Wear it on the way**, to save space in the bag.

Then say what you plan to do. Start from a **trip type**, and the app ticks the usual activities for you. Change whatever you like.

| Trip type | Ticked for you |
| --- | --- |
| City break | Walking tour, museums, café, shopping, one restaurant evening |
| Culture trip | Museums, churches, walking tour, one show, one restaurant evening |
| Food and markets | Street market, farmers' market, café, food tour, two restaurant evenings |
| Active trip | Full-day hike, easy walk, viewpoint, café |
| Beach and sun | Beach, pool, café, one restaurant evening |
| Work trip | Meetings, café, one restaurant evening |
| My own mix | Nothing |

You can tick activities separately for each place, so you can have museums in one city and hikes in the next.

| Group | Activities you can tick | What it changes |
| --- | --- | --- |
| **City day** | Walking tour, museum or gallery, street market, farmers' market, shopping and sales, café, food tour or cooking class, park or garden, zoo or theme park | Comfortable shoes, and layers you can take off indoors |
| **Churches and holy places** | Church, cathedral or monastery, synagogue, mosque | Shoulders and knees covered. A scarf is added if you have one |
| **Day trip** | Nearby town, countryside, vineyard, winery or wine tasting, bike tour, boat trip | Comfortable shoes, and always an umbrella or a rain jacket with you. A winery is a little smarter. A bike tour means trousers and closed shoes, but not sports clothes |
| **Evening out** | Restaurant, fine dining or Michelin star, drinks or aperitivo, theater, opera or ballet, concert, club or party | Something dressier. For a show: no tank tops, shorts or flip-flops. For fine dining: the dressiest things you own, without jeans or sneakers |
| **Nature** | Easy walk, viewpoint, full-day hike, cycling | Shoes with good grip. For a hike or cycling also sports clothes and a rain jacket, and no jeans |
| **Water** | Beach | Easy clothes over a swimsuit, and something fresh for the evening |
| **Pool and spa** | Pool, spa or thermal baths | Adds a swimsuit, flip-flops and a cover-up to the list |
| **Work** | Meetings, conference | Smart clothes that stay comfortable all day |
| **Sport** | Gym, running | Adds one set of sports clothes and sports shoes to the list |

### Step 2: Day by day (optional)

City, church, pool and sport activities fit into any day. For the others, such as a hike or a restaurant, a small box next to the activity asks **how many times**.

Click **Suggest my days** to see which day each activity gets. Hikes, day trips and the beach go on the driest days. Change any cell if you already have tickets or a reservation:

| Day | Daytime | Evening |
| --- | --- | --- |
| Sunday, Florence | City day | Free |
| Monday, Florence | City day | Restaurant |
| Tuesday, Florence | Day trip | Free |
| Wednesday, Milan | City day | Opera |

Outfits follow this plan, so moving the opera also moves the outfit for it. If you skip this step, the app uses its own suggestion.

### Step 3: About you

| Question | Choices | What it changes | Default |
| --- | --- | --- | --- |
| Do you get cold quickly? | Yes, no | Warmer outfits | No |
| Do you get hot quickly? | Yes, no | Lighter outfits | No |
| How much will you walk? | A little, a few hours, most of the day | Which shoes are allowed | A few hours |
| How do you like to dress on trips? | Relaxed, balanced, dressed up | Choice between everyday and smart items | Balanced |
| How much color? | Neutral, a little, a lot | 0, 1 or 2 bright items in an outfit | A little |

**If you get both cold and hot quickly, tick both.** The app then stays closer to the ideal warmth, and prefers several thin layers over one thick one.

### Step 4: Your bag

| Field | Choices | What it changes | Default |
| --- | --- | --- | --- |
| Bag | Small trolley or suitcase | How often you wear things again, and how much variety you get | Small trolley |
| Laundry day | None, or a date | Clothes count as clean again from the next day | None |
| Spare top | Yes, no | Adds one top for spills and surprises. A suitcase always gets a spare top and a spare pair of trousers | No |
| Must pack | Pick items from your wardrobe | These are always on the list | None |
| Leave at home | Pick items from your wardrobe | These are never suggested | None |

Click **Plan my trip**. You can return to the form, change an answer and plan again. Your last trip is saved on your computer.

## Example trips

Three ways to fill in the form. The first one is the example in the app.

| | Florence and Milan in January | Barcelona in June | Work trip to Berlin |
| --- | --- | --- | --- |
| **Type** | City break | My own mix | Work trip |
| **Places** | Florence 3 days, Milan 3 days | Barcelona, 5 days | Berlin, 3 days |
| **Activities** | Walking tour, museums, churches, market, shopping | Walking tour, beach 2 times, hike 1 time | Meetings 2 times, museum |
| **Evenings** | Restaurant 1 time in each city | Restaurant 2 times | Concert 1 time |
| **About you** | Gets cold and hot quickly, walks most of the day | Gets hot quickly, a lot of color | Dressed up |
| **Bag** | Small trolley | Suitcase, laundry on day 3 | Small trolley, spare top |

## Use your own wardrobe

You need one table, and preferably one photo per item. **You do not edit any code.**

**The easy way: upload it in the app**

1. Copy `data/example/wardrobe.csv` somewhere convenient, open it in Excel or Google Sheets, and replace the rows with your own items. Save it as **CSV UTF-8**, not as an Excel workbook.
2. In the app, click **How to add my wardrobe** at the top.
3. Under **Or upload it here**, choose the table and its photos together, and click **Upload my wardrobe**.

The app checks the table first. If something is wrong, it tells you the row and changes nothing. If it is fine, the files are copied into `data/my` on your computer, and a table you uploaded before is kept as `data/my/wardrobe_backup.csv`. It also tells you which items name a photo that it can't find. Photos can be `.png`, `.jpg`, `.webp` or `.gif`, up to 300 MB in one upload.

**Or put the files there yourself**

1. Copy `data/example/wardrobe.csv` to `data/my/wardrobe.csv`.
2. Open it in Excel or Google Sheets and replace the rows with your own items. Save it as **CSV UTF-8**, not as an Excel workbook.
3. Put your photos in `data/my/photos`.
4. Choose **My wardrobe** at the top of the page. You don't need to restart the app.

Include shoes, hats, scarves, gloves, bags and umbrellas. For a winter trip, 25 to 40 items are a good start.

### The table

```csv
name,category,color,photo,pattern,warmth,windproof,rain,formality,comfort,favorite
Black wool coat,coat,black,coat.png,plain,5,no,0,2,3,yes
Striped top,long_sleeve,navy,striped.png,stripes,,,,,,
White sneakers,sneakers,white,sneakers.png,,,,0,1,3,
```

Only the first three columns are required. If you leave another column empty, the app uses the usual value for that category.

| Column | What to write |
| --- | --- |
| `name` | Any name that helps you recognize the item. Each name can appear once |
| `category` | One of the categories below |
| `color` | Main color, such as `black`, `cream` or `mustard` |
| `photo` | File name. Without a photo, the app shows a simple drawing |
| `pattern` | `plain`, `stripes`, `checks`, `floral` or `other` |
| `warmth` | 1 (very light) to 5 (very warm), compared with other items of any kind |
| `windproof` | `yes` or `no` |
| `rain` | 0 not resistant, 1 light rain, 2 real rain |
| `formality` | 1 everyday, 2 nice dinner, 3 formal |
| `comfort` | 3 all day, 2 a few hours, 1 short evenings only |
| `favorite` | `yes` for items you love. The app prefers them |

<details>
<summary><b>All categories</b></summary>

| Type | Categories |
| --- | --- |
| Tops | `tank_top`, `tshirt`, `long_sleeve`, `shirt`, `blouse` |
| Under layer | `thermal_top`, `tights` |
| Dresses and jumpsuits | `dress`, `jumpsuit` |
| Bottoms | `jeans`, `trousers`, `sport_trousers`, `skirt`, `shorts` |
| Warm layers | `thin_sweater`, `thick_sweater`, `cardigan`, `fleece`, `vest` |
| Outer layer | `light_jacket`, `rain_jacket`, `coat`, `down_jacket` |
| Shoes | `sneakers`, `sport_shoes`, `boots`, `hiking_shoes`, `dress_shoes`, `sandals`, `flip_flops` |
| Accessories | `hat`, `sun_hat`, `scarf`, `gloves`, `umbrella`, `day_bag`, `evening_bag` |
| Swimming | `swimsuit`, `cover_up` |

The usual values for each category are in `data/categories.csv`.

</details>

**Tip:** give your photos to an AI assistant, ask it to fill in this table, and then correct it. It can see the color and the type. Only you know what is comfortable and what you love.

### Nicer photos (optional)

This tool removes the background from all your photos at once. It needs several large packages, so install them in a separate environment. That way they do not change the versions that your other Python projects use.

On Windows:

```
python -m venv .venv
.venv\Scripts\python -m pip install "rembg[cpu]" pillow-heif
.venv\Scripts\python remove_background.py my_photos data/my/photos
```

On macOS or Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install "rembg[cpu]" pillow-heif
.venv/bin/python remove_background.py my_photos data/my/photos
```

Replace `my_photos` with your own folder. Add `--rename item` at the end to call the results `item_01.png`, `item_02.png` and so on. The results have no hidden data, such as the place or time of the photo. Everything runs on your computer. The first run downloads a model of about 180 MB. Your original photos do not change.

For good results:

- Use a background of a **different color** from the item.
- Photograph one item at a time, flat on a bed or floor. A pair of shoes is one item.
- Use daylight, without flash, so that the colors are right.

Then open `_check.png` in the output folder. It shows every photo before and after, and marks the ones that may need a new photo. It still includes the original backgrounds, so do not publish it.

## How it decides

The app follows simple rules. No AI runs inside it, so the same answers and the same weather always give the same result.

| It considers | The main rules |
| --- | --- |
| **Weather** | Enough warmth for the feels-like temperature in each part of the day, plus wind and rain |
| **Activity** | Clothes and shoes that suit the plan for that day |
| **Comfort** | Shoes that match how much you walk, and layers you can remove indoors |
| **Style** | Colors, patterns and how dressy the items are. Favorites come first |

### Weather

Weather comes from [Open-Meteo](https://open-meteo.com/).

- **Up to 16 days ahead:** a real forecast, with hourly details.
- **Later than that:** the same dates in the last five years. The page labels this **Estimate** and does not show hours. Plan again about two weeks before you leave.

### Warmth

Every item has a warmth value, and layers add up. With the example wardrobe, a dry day looks like this:

| Feels like | What you usually get |
| --- | --- |
| 25 °C | A light top |
| 21 °C | A top with sleeves |
| 17 °C | A top and one warm layer |
| 13 °C | A top and two warm layers |
| 10 °C | A top, one warm layer and a warm coat |
| 5 °C | The same, with a hat, scarf and gloves |
| 0 °C | The same, with two warm layers |
| -5 °C | The same, with a thermal top |

What stays on after you take off your coat and sweaters must also be comfortable in a heated room.

### Rain and wind

In a city, an umbrella is enough unless the wind is strong. On hikes, bike rides and boat trips you always carry a rain jacket. If rain is expected and you have no shoes for it, the app tells you.

### Style

- At most one item with a pattern in an outfit.
- Bright items are limited by your answer to "How much color?".
- Fleece and sportswear are used in a city only if nothing else works, and the app says so.
- A little variety: tops in different colors, and not the same color from top to bottom.

### Wearing things again

| Item | Small trolley | Suitcase |
| --- | --- | --- |
| Tops and tank tops | 2 days | 1 day |
| Thermal tops and tights | 2 days | 2 days |
| Dresses | 2 days | 2 days |
| Trousers, jeans, skirts and shorts | 4 days | 2 days |
| Sweaters, coats, shoes and accessories | No limit | No limit |

A suitcase also has room for more variety:

- **Evening shoes.** For an evening out, the app prefers dressier shoes than your walking shoes. If your walking shoes are already smart enough, it keeps them.
- **Less repetition.** The same outfit is not repeated, and tops come in more colors.
- **A spare outfit.** One spare top and one spare pair of trousers, for spills and surprises.

For the example trip, the trolley takes 17 things and the suitcase takes 24.

## Limits and next steps

**Good to know**

- The warmth rules were tuned on one winter week in Jerusalem. Below 5 °C and in hot weather, treat them as a rough guide.
- The app knows style rules, not your taste. Use **Swap** and **favorite** to guide it.
- It suggests what to wear between 8:00 and 24:00. For an early flight, use the morning outfit and add a layer.

**Planned**

- [x] Suitcase size
- [ ] Extra-large size
- [ ] Snow and skiing
- [ ] Hot weather: rules tuned on real hot days, with light fabrics and more sun protection
- [ ] Trekking for several days, with a backpack. Full-day hikes already work
- [ ] Color schemes
- [x] Upload the wardrobe table and photos on the page
- [ ] Add and edit single items on the page
- [ ] Save several trips by name, and choose one from a list next to the wardrobe
- [ ] Tabs for wardrobes, trips, what to pack and what to wear
- [ ] Suggest the category and color from a photo

## Questions and problems

<details>
<summary><b>The app says something is missing. What now?</b></summary>

It never invents clothes. The message gives the day and what would solve it, such as "Shoes for rain (Milan, Fri 29 Jan): add a pair with rain 1 or 2." You can add the item, or continue with the best outfit the app found.

</details>

<details>
<summary><b>An activity that I plan is missing from the form. Can you add it?</b></summary>

Yes. Please [open an issue](https://github.com/adiyeru/wardrobe-packer/issues) with the activity and what people usually wear for it. This is how the bike tour, the winery and fine dining were added, after a reviewer's suggestion.

Until then, tick the activity that needs the most similar clothes:

| You plan | Tick |
| --- | --- |
| Photography tour | Walking tour |
| Kayaking | Boat trip |
| Jazz bar | Drinks or aperitivo |
| Wedding or gala dinner | Fine dining or Michelin star |

If you know Python, you can add it yourself. The activities are in `trip.py`, and their clothing rules are in `outfits.py`.

</details>

<details>
<summary><b>My CSV file is not accepted</b></summary>

The message gives the row, the column and the accepted values. Check that you saved the file as CSV and not as an Excel workbook.

</details>

<details>
<summary><b>"python" is not found, or "can't open file app.py"</b></summary>

- On Windows, try `py` instead of `python`. On macOS or Linux, try `python3`.
- For "can't open file", the terminal is in another folder. Run `cd wardrobe-packer` first.

</details>

<details>
<summary><b>The page does not open</b></summary>

Keep the terminal open while you use the app. If it says that port 5000 is in use, start it with `python app.py --port 5001` and open http://127.0.0.1:5001.

</details>

<details>
<summary><b>The weather does not load</b></summary>

Check your internet connection, and then run `python weather.py Milan`. It tries the weather service and shows what came back.

</details>

<details>
<summary><b>Where do my photos and plans go?</b></summary>

They stay on your computer. Everything in `data/my` is ignored by Git, so it is not uploaded by mistake. Only the place and the dates are sent to the weather service, Open-Meteo.

</details>

<details>
<summary><b>Does it work offline?</b></summary>

The example always does. Your own trip works offline after its weather has been loaded once. "Hour by hour" shows when the forecast was loaded.

</details>

<details>
<summary><b>Can I use it without photos?</b></summary>

Yes. Each item without a photo gets a simple drawing in its own color.

</details>

**Did not find your answer?** Please [open an issue](https://github.com/adiyeru/wardrobe-packer/issues). I will answer there and add the answer to this page.

## For developers

### Run the tests

```
python -m pip install pytest
python -m pytest
```

All the tests should pass in a few seconds. They use made-up weather, need no internet and never touch your own files in `data/my`.

### What the tests check, and why

A mistake in this app is easy to miss: the page still looks fine, but you are cold in Milan or have no clean top on the last day. The tests look for exactly these mistakes.

| File | What it checks | Why it matters |
| --- | --- | --- |
| `test_wardrobe.py` | Empty columns get their usual values. Files saved by Excel and names in Hebrew are read correctly. Mistakes in the table give a message with the row and the accepted values | Everyone fills in their own table, so this is where most mistakes will happen |
| `test_trip.py` | A travel day belongs to the right place. Hikes get the driest day. Wrong dates and too many activities are explained | Every outfit depends on the plan for that day |
| `test_weather.py` | Near dates use the forecast, and later dates use the last five years. Saved weather works offline. A trip can mix both kinds | The wrong weather gives the wrong clothes, even if all the other rules are right |
| `test_packing.py` | Enough warmth, shoes and umbrella for rain, covered shoulders in churches, no jeans on a hike, dressier clothes for the opera and for fine dining, nothing worn too often. The packing list matches the outfits, and Swap does not change it | These are the promises of the app |
| `test_app.py` | The example works without internet. The page shows problems clearly. Text from the wardrobe table cannot run as code on the page, and photos are read only from their own folder | The page must work for someone who opens it for the first time, and it must be safe |

**What the tests do not check:** whether the weather service is available right now (run `python weather.py Milan` for that), how the page looks, and whether you like the outfits. Those need a person.

### Files

| File | What it does |
| --- | --- |
| `app.py` | The web page (Flask) |
| `trip.py` | Trip types, activities and the day-by-day plan |
| `wardrobe.py` | Reads and checks the CSV file |
| `weather.py` | Forecast, past years and saved copies |
| `outfits.py` | Rules for warmth, rain, comfort and style |
| `packing.py` | Finds a small set of items that covers the trip, and swaps outfits |
| `remove_background.py` | Optional photo tool |
| `data/categories.csv` | Categories and their usual values |
| `data/example/` | The example wardrobe, trip and saved weather |
| `data/my/` | Your own files, which Git ignores |
| `tests/` | Automatic tests, explained above |

Suggestions and bug reports are welcome as issues.

## Use of AI

I described what I wanted and made the decisions, and Claude helped me write this README. Claude then generated the code from it. The main prompts are in [PROMPTS.md](PROMPTS.md).

## Credits

- Weather data by [Open-Meteo.com](https://open-meteo.com/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Inspiration for clothing by the hour: [02ws, Jerusalem weather](https://www.02ws.co.il/)
- Warmth values: [The Engineering Toolbox](https://www.engineeringtoolbox.com/clo-clothing-thermal-insulation-d_732.html)
- Background removal tool built on [rembg](https://github.com/danielgatis/rembg)

## About

I wrote this project as part of the course [WIS Programming in Python using AI](https://github.com/Code-Maven/wis-python-course-2026-10) at the Weizmann Institute of Science.

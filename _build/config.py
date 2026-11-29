"""Catalog data for Zeen Arts – The Art Collection.

quad: canvas corners in the source photo as percentages [TL, TR, BR, BL] (x%, y%).
panels: for multi-panel sets, a list of quads (one per panel) in display order.
size: (width_in, height_in) of ONE canvas as displayed.
rotate: degrees counter-clockwise applied after perspective correction.
scene: mockup room type.
wall: wall colour for the mockup.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
FONTS = BUILD / "fonts"
PROC = BUILD / "processed"
MOCK = BUILD / "mockups"


def src(n):
    """Source photo by contact-sheet number (#1..#28), or a file name in the catalog folder."""
    if isinstance(n, str):
        return ROOT / n
    files = sorted(ROOT.glob("WhatsApp Image 2026-11-08 at 12.*.jpeg"))
    return files[n - 1]


LOGO = ROOT / "WhatsApp Image 2026-11-08 at 1.19.42 PM.jpeg"

BRAND = {
    "green": (95, 101, 63),
    "green_dark": (74, 80, 48),
    "orange": (240, 122, 18),
    "cream": (251, 242, 228),
    "ink": (62, 58, 50),
}

CONTACTS = [
    # label, display text, url
    ("WhatsApp", "+91 96864 45120", "https://wa.me/919686445120"),
    ("Instagram", "@zeen_arts_", "https://www.instagram.com/zeen_arts_"),
    ("Facebook", "Zeen Arts", "https://www.facebook.com/share/1Dvkc4y1tw/"),
    ("YouTube", "@zeenarts1", "https://youtube.com/@zeenarts1"),
]

MEDIUM = "Acrylic on Canvas"
STYLE = "Texture Art"
YEAR = "2026"

ART = [
    dict(
        no=1, name="Beach", title="Shoreline Symphony", src=27, size=(10, 12),
        # photographed stacked top-to-bottom; each panel is cropped along its real seam,
        # then rotated so the set hangs side by side (top panel -> left).
        panels=[
            [(24.6, 2.0), (72.0, 2.4), (70.9, 32.2), (21.9, 30.6)],
            [(21.9, 31.4), (70.9, 33.0), (70.1, 63.8), (19.4, 62.2)],
            [(19.4, 63.0), (70.1, 64.6), (70.2, 96.4), (17.8, 97.0)],
        ],
        rotate=90,
        scene="sofa", wall=(236, 231, 222),
        tagline="Let the tide come in...",
        story=(
            "Somewhere between the last footprint and the first wave, the world grows quiet. "
            "Shoreline Symphony was born in that moment, looking down at the sand as the tide rolls in, "
            "layer after layer, like music written in foam. Thick, textured waves of turquoise and white "
            "curl across three panels, each one picking up the rhythm where the last one left off. "
            "A trail of footprints wanders along the golden shore, a reminder that someone walked here, "
            "unhurried, listening. Let your eyes travel across the set and you can almost hear it: "
            "the hush, the rush, the gentle retreat. A triptych that turns any wall into a walk by the sea."
        ),
    ),
    dict(
        no=2, name="Mountain", title="Above the Clouds", src=17, size=(36, 24),
        quad=[(3.0, 7.0), (97.3, 7.0), (97.3, 93.8), (3.0, 93.8)],
        scene="sofa", wall=(229, 221, 208),
        tagline="Rise above it all...",
        story=(
            "High above the world, where the air is thin and the silence endless, the mountains catch "
            "the last fire of the day. Above the Clouds holds on to that fleeting golden hour, when the sun "
            "slips low and paints every snowy ridge in amber, rose and lavender. Bold palette-knife strokes "
            "carve the peaks, so the snow seems to glitter as the light moves across the canvas. Below, a sea "
            "of mist drifts between the valleys while dark pines stand guard at the edge. A painting for "
            "dreamers and wanderers, and a quiet reminder that the view is always worth the climb."
        ),
    ),
    dict(
        no=3, name="3 Ladies", title="The Gathering", src=5, size=(18, 24),
        quad=[(0.5, 0.5), (99.5, 0.5), (99.5, 99.5), (0.5, 99.5)],
        scene="sideboard", wall=(236, 228, 214),
        tagline="Stronger together...",
        story=(
            "Three women stand shoulder to shoulder against a sky of pure gold. Their wide-brimmed hats tilt "
            "like crowns, and their flowing robes swirl with bold patterns of black, white and burnt orange. "
            "They need no faces to tell their story; the way they stand says everything: strength, grace and "
            "the quiet confidence of women who have walked through life together. The Gathering is a "
            "celebration of sisterhood and friendship, of the bond between those who hold each other up. "
            "Warm, striking and full of character, it brings energy and elegance to every room it graces."
        ),
    ),
    dict(
        no=4, name="Single Lady", title="Grace in Gold", src=18, size=(8, 10),
        quad=[(5.0, 7.8), (97.2, 7.6), (97.2, 95.2), (4.0, 95.0)],
        scene="shelf", wall=(222, 214, 202),
        tagline="Elegance in every layer...",
        story=(
            "She steps out of the shadow and into the light, and the canvas divides itself to honour her. "
            "On one side, a sea of textured black ripples; on the other, a wall of gleaming gold ridges you "
            "can trace with your fingertips. Between the two stands a woman in a flowing white dress, her "
            "golden hat tipped low, her face turned away as if she is listening to something only she can "
            "hear. Grace in Gold is about poise, about holding your own between two worlds. "
            "Small in size, yet bold in presence."
        ),
    ),
    dict(
        no=5, name="Boho Art", title="Boho Reverie", src=6, size=(16, 20),
        panels=[
            [(8.0, 27.6), (37.4, 27.6), (37.4, 61.6), (8.0, 61.6)],
            [(38.4, 27.4), (63.4, 27.4), (63.4, 61.8), (38.4, 61.8)],
            [(64.0, 27.6), (92.0, 27.6), (92.0, 61.8), (64.0, 61.8)],
        ],
        fit="stretch",
        scene="sofa", wall=(234, 222, 204),
        tagline="Warmth you can touch...",
        story=(
            "Step through the arches and into a sun-warmed afternoon. Boho Reverie unfolds across three "
            "sculpted panels, each one a doorway into a calm, earthy world: a terracotta stair climbing towards "
            "a setting sun, a tall leaf unfurling in a golden niche, slender vases filled with dried grasses. "
            "The raised, sand-like texture around every arch catches the light like old plaster walls in a "
            "desert courtyard, while palm and monstera leaves spill gently over the edges. Together, the three "
            "panels feel like a slow, deep breath: warm, grounded and quietly joyful."
        ),
    ),
    dict(
        no=6, name="Leopard", title="Golden Gaze", src=19, size=(16, 20),
        quad=[(5.0, 9.6), (94.6, 9.6), (94.6, 94.2), (5.0, 94.2)],
        scene="armchair", wall=(216, 210, 198),
        tagline="Wild at heart...",
        story=(
            "Out of the darkness, a leopard turns its head and gazes into the distance. Every rosette on its "
            "coat has been built up stroke by stroke, so the fur almost seems to ripple beneath the light. "
            "Its amber eye is calm and focused, the look of a creature that knows its own power and has "
            "nothing to prove. Set against a deep black background, the warm gold of its coat glows like "
            "embers. Golden Gaze is a tribute to quiet strength and confidence, a statement piece for anyone "
            "who admires beauty that is wild, patient and unafraid."
        ),
    ),
    dict(
        no=7, name="Balcony", title="The Royal Balcony", src=9, size=(12, 18),
        quad=[(0.8, 0.8), (99.2, 0.8), (99.2, 99.2), (0.8, 99.2)],
        scene="console", wall=(234, 219, 198),
        tagline="Your window to paradise...",
        story=(
            "Imagine standing in the doorway of an old palace, the carved wooden jharokha cool beneath your "
            "hand, as the evening sun sinks into the sea. The Royal Balcony invites you into that moment. "
            "A brass lantern sways beneath a scalloped arch, a palm bends in the breeze, and the water glitters "
            "gold all the way to a distant fort on the shore. Every pillar, lattice and railing is sculpted in "
            "raised texture, so the architecture feels real enough to lean on. A piece that brings heritage, "
            "warmth and a royal sense of calm into your home."
        ),
    ),
    dict(
        no=8, name="Mushroom", title="Fairy Glow", src=23, size=(4, 4),
        quad=[(3.2, 3.2), (96.8, 3.2), (96.8, 96.8), (3.2, 96.8)],
        scene="shelf", wall=(208, 212, 192),
        tagline="Believe in a little magic...",
        story=(
            "Deep in the forest, after the sun has gone, the tiny lights come out to play. Fairy Glow is a "
            "little window into that hidden world: soft golden orbs drifting between the tree trunks, ivy "
            "climbing towards the canopy, and a cluster of red-capped mushrooms standing proud among wild "
            "violets and clover. It feels like the moment just before something magical happens. Though it "
            "measures only four inches square, this miniature holds a whole story, the kind you believed in "
            "as a child and secretly still do."
        ),
    ),
    dict(
        no=9, name="Batman", title="Guardian of Gotham", src=13, size=(4, 6), price="699/-",
        quad=[(1.0, 13.6), (93.4, 13.4), (90.6, 73.8), (8.0, 73.8)],
        scene="easel", wall=(212, 212, 210),
        tagline="Every city needs a hero...",
        story=(
            "In a city that never sleeps, one silhouette keeps watch. Guardian of Gotham captures the Dark "
            "Knight in bold shadow against a blood-red sky, his cowl sharp, his gaze fixed on the streets "
            "below. A single streak of white light cuts across his face, and the bat emblem glows faintly "
            "through the darkness. Painted with fast, confident strokes, this small canvas carries the energy "
            "of a comic panel frozen in time. For every fan who grew up believing that heroes need no "
            "superpowers, only courage."
        ),
    ),
    dict(
        no=10, name="F1", title="Red Velocity", src=12, size=(6, 8),
        quad=[(3.8, 2.6), (97.2, 2.2), (97.4, 96.4), (3.4, 96.6)],
        scene="shelf", wall=(220, 218, 213),
        tagline="Built for speed...",
        story=(
            "Helmet on, visor up, eyes fixed on the line ahead. Red Velocity captures the silent seconds "
            "before the lights go out, when a driver sits perfectly still and the whole world holds its "
            "breath. The helmet gleams in bold scarlet and white, the racing suit carries the famous prancing "
            "horse, and below it all the car waits, low and ready, its tyres hungry for the track. Loose, "
            "energetic strokes in grey and black give the background a rush of speed. For every racing fan "
            "whose heart beats a little faster on race day."
        ),
    ),
    dict(
        no=11, name="2 Lilies", title="Silent Bloom", src=4, size=(12, 24),
        quad=[(16.0, 2.0), (75.8, 2.0), (75.0, 92.4), (14.6, 92.4)],
        scene="bed", wall=(216, 218, 206),
        tagline="Beauty in stillness...",
        story=(
            "Two flowers rise from the dark: one open to the world, one still holding its secret. Silent "
            "Bloom is a study in quiet contrast, with pure white petals glowing softly against deep charcoal "
            "and long green stems curving gracefully towards each other. Light falls gently on every fold, so "
            "the blossoms look almost luminous, as if lit by the moon. There is something peaceful about this "
            "painting, like a pause in a busy day. Tall and elegant, it suits a hallway, a bedroom or any "
            "space that needs a touch of calm sophistication."
        ),
    ),
    dict(
        no=12, name="Deer", title="The Forest Light", src=20, size=(12, 24),
        quad=[(16.4, 1.4), (82.4, 1.2), (79.4, 96.6), (18.6, 96.6)],
        scene="armchair", wall=(229, 216, 194),
        tagline="Follow the light...",
        story=(
            "Morning breaks through the forest, and the whole world turns to gold. At the end of a winding "
            "stream, a lone stag pauses, ears alert, bathed in light that pours through the autumn leaves. "
            "Every branch glows in amber, rust and green, and the water carries the reflection of the sky "
            "all the way to your feet. The Forest Light is about those rare, still moments when nature lets "
            "you in on its secrets. Tall and luminous, it brings warmth, serenity and a sense of wonder to "
            "any wall."
        ),
    ),
    dict(
        no=13, name="Koi Fish", title="Flowing Grace", src=2, size=(10, 12),
        quad=[(0.3, 0.3), (99.7, 0.3), (99.7, 99.7), (0.3, 99.7)],
        scene="console", wall=(220, 227, 223),
        tagline="Go with the flow...",
        story=(
            "A single white koi glides through still water, its long fins trailing like silk. Flowing Grace "
            "is sculpted in thick, raised layers, so the fish truly lifts off the canvas, every fin rippling "
            "with texture and touched with flecks of gold. Around it, the water swirls in teal and antique "
            "gold, with circular ripples spreading wherever it has passed. The koi has long stood for "
            "perseverance, good fortune and transformation, and this piece carries that meaning softly: keep "
            "moving gracefully, whatever the current."
        ),
    ),
    dict(
        no=14, name="Mosque", title="The Blue Sanctuary", src=7, size=(12, 16),
        quad=[(4.4, 6.6), (95.6, 6.8), (95.0, 96.6), (4.4, 96.4)],
        scene="sideboard", wall=(227, 230, 233),
        tagline="Peace that reflects...",
        story=(
            "Across the still water, a mosque rises in white and sapphire, its domes stacked like gentle "
            "waves and its slender minarets reaching for the sky. The Blue Sanctuary captures the peace of "
            "early morning, before the city wakes, when the air is cool and the call to prayer drifts across "
            "the water. Thick, textured strokes give the domes and towers a carved, three-dimensional feel, "
            "while the reflection below shimmers softly. A painting of faith, stillness and quiet devotion, "
            "and a meaningful gift for the ones you love."
        ),
    ),
    dict(
        no=15, name="Curtain", title="The Pink Escape", src=11, size=(10, 12),
        quad=[(1.0, 9.0), (97.2, 9.4), (97.2, 76.4), (1.0, 76.4)],
        scene="armchair", wall=(235, 220, 214),
        tagline="Dare to step through...",
        story=(
            "What if you could pull back the wall and step into another world? In The Pink Escape, the "
            "plaster cracks, the bricks give way, and a curtain sweeps aside to reveal a serene lake framed "
            "by mountains and blossoms. A woman in a flowing pink gown stands at the edge, gazing out, while "
            "her dress spills beyond the frame and into our world. Built in raised texture, the cracks, bricks "
            "and fabric feel real to the touch. A painting about breaking free, and the courage to chase the "
            "view you have always dreamed of."
        ),
    ),
    dict(
        no=16, name="Putty Pot", title="Little Window, Big Sea", src=16, size=(4, 4),
        quad=[(14.6, 25.2), (82.4, 23.0), (85.0, 75.2), (16.2, 78.0)],
        scene="easel", wall=(232, 226, 212),
        tagline="A summer you can keep...",
        story=(
            "Some windows are small, but the views they hold are endless. This miniature opens onto a calm "
            "blue sea, with sun-ripened lemons hanging overhead and a terracotta pot of wildflowers resting "
            "on the sill. The thick, sandy putty around the arch feels like an old Mediterranean wall, warmed "
            "by years of sunshine. Little Window, Big Sea is a holiday you can hold in your hand: slow summer "
            "days, salty air and nowhere to be. Perfect for a shelf, a bedside table or a sunny kitchen corner."
        ),
    ),
    dict(
        no=17, name="Small House", title="Home Sweet Home", src=26, size=(4, 4),
        quad=[(0.4, 0.4), (99.6, 0.4), (99.6, 99.6), (0.4, 99.6)],
        scene="shelf", wall=(221, 227, 211),
        tagline="Where the heart is...",
        story=(
            "At the end of a little dirt path, behind a riot of pink, red and white flowers, stands the "
            "cottage everyone dreams of. White walls, a warm brown roof, a green door and windows that seem "
            "to glow from within. Home Sweet Home is painted with tiny, careful dabs of colour, so the garden "
            "feels alive with blossoms and leaves. It captures the comfort of coming back to a place that is "
            "truly yours. A small piece with a big heart, and a beautiful housewarming gift."
        ),
    ),
    dict(
        no=18, name="Vintage Car", title="The Little Red Ride", src=14, size=(6, 6),
        quad=[(4.0, 20.2), (95.2, 20.0), (95.0, 87.4), (5.4, 88.4)],
        scene="easel", wall=(233, 223, 207),
        tagline="Take the scenic route...",
        story=(
            "Remember slow Sunday drives, windows rolled down, the hum of an old engine? The Little Red Ride "
            "brings it all back. A cherry-red vintage car rests on a sunlit cobblestone street, its round "
            "headlight glowing yellow and its chrome bumper catching the light. The warm golden background "
            "feels like late afternoon in an old European town, where nobody is in a hurry. A cheerful "
            "little piece for car lovers, dreamers and anyone who believes the journey matters more than "
            "the destination."
        ),
    ),
    dict(
        no=19, name="Blossom", title="The Blossom Path", src=21, size=(6, 6),
        quad=[(2.4, 2.0), (97.6, 2.0), (97.6, 97.6), (2.4, 97.6)],
        scene="shelf", wall=(231, 228, 218),
        tagline="New beginnings bloom here...",
        story=(
            "Spring has arrived, and the meadow knows it. A cherry tree bursts into pink blossom, its "
            "branches stretching across a clear blue sky, while yellow and white wildflowers carpet the hills "
            "below. A trail of grey stepping stones winds through the grass, inviting you to wander towards "
            "the distant mountains. The Blossom Path is painted in tiny, textured dabs that make every petal "
            "shimmer. A small celebration of new beginnings, fresh air and the simple joy of a sunny day."
        ),
    ),
    dict(
        no=20, name="Coffee", title="Brew & Books", src=22, size=(4, 6),
        quad=[(8.6, 9.8), (93.6, 9.8), (93.2, 90.6), (8.6, 90.6)],
        scene="easel", wall=(234, 220, 213),
        tagline="Sip, read, repeat...",
        story=(
            "A warm cup of coffee, a stack of well-loved books and nowhere to be. Brew & Books captures the "
            "simple pleasure of a slow afternoon. Steam curls gently from the cup, which rests on three books "
            "in sage, rust and blue, set against a soft pink wall. The colours are calm and cosy, the shapes "
            "simple and inviting. A little ode to readers, dreamers and coffee lovers everywhere, who know "
            "that the best stories are enjoyed with a hot drink in hand."
        ),
    ),
    dict(
        no=21, name="Heart of the Beast", title="Heart of the Beast", src=24, size=(6, 8),
        quad=[(6.4, 14.8), (95.0, 14.8), (94.2, 90.0), (6.4, 90.0)],
        scene="shelf", wall=(213, 216, 220),
        tagline="Loyalty speaks in silence...",
        story=(
            "Under a giant amber moon, a man and his dog stand at the edge of the water, side by side, saying "
            "nothing at all. They do not need to. Heart of the Beast is a story of loyalty, the silent kind "
            "that grows over years of long walks, shared quiet and unconditional love. Willow branches hang "
            "like a curtain overhead, the last light of sunset glows along the mountains, and the lake "
            "reflects it all in silver. Simple silhouettes, deep feeling. For everyone who has ever called a "
            "dog their best friend."
        ),
    ),
    dict(
        no=22, name="Build Abs", title="Skyline in Flames", src=15, size=(12, 16),
        quad=[(8.0, 9.8), (89.6, 9.6), (94.0, 94.6), (8.6, 95.0)],
        scene="console", wall=(217, 214, 208),
        tagline="The city never sleeps...",
        story=(
            "A city rises out of the mist, its towers glowing as if lit from within. Skyline in Flames is an "
            "abstract vision of the urban night, built with bold palette-knife strokes in black, grey, amber "
            "and fiery orange. The buildings are not drawn but suggested: stacked layers of colour that catch "
            "the light and spill their reflection into the water below. It feels like the moment a city comes "
            "alive after dark, full of energy, ambition and endless possibility. A modern, dramatic piece for "
            "living rooms and offices alike."
        ),
    ),
    dict(
        no=23, name="Greece", title="Santorini Lane", src=3, size=(12, 16),
        quad=[(22.2, 18.8), (81.4, 18.4), (81.6, 80.2), (21.6, 80.0)],
        scene="sideboard", wall=(237, 229, 214),
        tagline="Where little paths lead to big peace...",
        story=(
            "Follow the narrow lane between whitewashed houses, past blue doors and pots of red geraniums, "
            "and you will find the sea waiting at the end. Santorini Lane captures the slow magic of a Greek "
            "island afternoon: bougainvillea tumbling from balconies, clouds drifting over the water, tiny "
            "sailboats on the horizon. And there, on the warm stones, a little black cat quietly takes it all "
            "in. Painted in thick, sunlit texture, the walls almost feel warm to the touch. A painting that "
            "whispers: slow down, you are on holiday now."
        ),
    ),
    dict(
        no=24, name="Big Pot", title="The Silver Vase", src=8, size=(12, 16),
        quad=[(0.3, 0.3), (99.7, 0.3), (99.7, 99.7), (0.3, 99.7)],
        scene="bed", wall=(215, 211, 206),
        tagline="Let your colours bloom...",
        story=(
            "Against a dark, moody background, a silver-blue vase overflows with blossoms that seem to burst "
            "into light. Pinks, magentas, violets and touches of turquoise spill outward in thick, sculpted "
            "dabs of paint, a few petals drifting down to rest on the ledge below. The vase itself is "
            "textured like weathered stone, cool and solid beneath the explosion of colour. The Silver Vase "
            "is about abundance and the fleeting beauty of a bouquet at its peak. Dramatic and romantic at "
            "once, it brings depth and life to any room."
        ),
    ),
    dict(
        no=25, name="Boat", title="Lantern on the Sea", src=25, size=(12, 16),
        quad=[(4.6, 3.6), (91.8, 3.8), (91.8, 96.4), (4.6, 96.2)],
        scene="armchair", wall=(211, 217, 218),
        tagline="Be your own light...",
        story=(
            "The night is deep and the sea stretches in every direction, yet one small light refuses to go "
            "out. A lone traveller sits in a wooden boat, holding a lantern high, its warm glow spilling "
            "across the dark teal waves. Lantern on the Sea is a quiet, powerful image of hope and courage, "
            "of finding your way even when the path ahead is not clear. Shimmering brushwork on the water "
            "draws your eye towards the light. A soulful piece for a bedroom, study or meditation corner."
        ),
    ),
    dict(
        no=26, name="Pink Bird", title="Crimson Sky", src=10, size=(12, 24),
        quad=[(4.6, 12.8), (99.0, 12.8), (99.0, 83.0), (4.6, 83.0)],
        scene="bed", wall=(233, 225, 221),
        tagline="Spread your wings...",
        story=(
            "In a sky washed with crimson and rose, a single white crane spreads its wings and takes flight. "
            "Below, the water mirrors the colours above in soft, glimmering ripples. Crimson Sky is a "
            "painting about freedom, the courage to leave the ground behind and trust the wind. Its rich, "
            "glowing background deepens towards the edges like velvet, drawing the eye straight to the bird "
            "at its heart. Minimal yet emotional, it fills a room with warmth and calm, a beautiful choice "
            "for anyone starting a new chapter."
        ),
    ),
    dict(
        no=27, name="3 Abstract", title="Dreamscape Trilogy", src=1, size=(10, 12),
        panels=[
            [(2.0, 9.6), (33.0, 9.6), (33.0, 92.0), (2.0, 92.0)],
            [(34.2, 9.0), (64.8, 9.0), (64.8, 91.0), (34.2, 91.0)],
            [(65.6, 7.6), (97.0, 7.6), (97.0, 92.4), (65.6, 92.4)],
        ],
        scene="sofa", wall=(226, 223, 230),
        tagline="Lose yourself in colour...",
        story=(
            "Somewhere between dusk and dream, the world dissolves into colour. Dreamscape Trilogy flows "
            "across three canvases in streaks of lavender, blush pink, periwinkle and midnight, all meeting at "
            "a glowing golden horizon. Is it a forest at twilight, city lights shimmering on water, or a "
            "memory just out of reach? That is for you to decide. Vertical strokes fall like rain, while the "
            "band of gold ties the three panels into one continuous, dreamy scene. A modern abstract set that "
            "adds softness and mystery to any space."
        ),
    ),
    dict(
        no=28, name="DIY Pot", title="Whispers in Relief", src=28, size=(12, 16),
        quad=[(24.6, 7.6), (78.2, 7.6), (78.2, 70.0), (24.6, 70.0)],
        scene="console", wall=(235, 225, 210),
        tagline="Art you can feel...",
        story=(
            "Run your fingers across this canvas and it answers back. Whispers in Relief is a fully sculpted "
            "piece, where golden leaves rise from the surface, a textured vase holds a spray of white "
            "blossoms, and a delicate lace drape falls softly across the scene. Every element is raised in "
            "relief, so light and shadow shift through the day, revealing new details each time you look. "
            "Soft ivory, beige and antique gold make it effortlessly elegant. A true statement piece for "
            "those who love art they can feel as well as see."
        ),
    ),
    dict(
        no=29, name="Blindfolded Horses", title="Beyond What We See", src="Beyond What We See - source.jpeg",
        size=(20, 30),
        quad=[(1.8, 1.0), (97.0, 0.9), (99.6, 99.3), (0.4, 97.4)],
        trim=(1.2, 1.2, 1.2, 1.2),
        scene="sofa", wall=(232, 220, 200),
        tagline="Trust the journey...",
        story=(
            "Three horses run as one through a storm of golden dust: white, chestnut and black, each with "
            "its eyes bound. They stand for hope, courage and the unknown. Beyond What We See is about how "
            "often we become so obsessed with seeing what comes next that we forget to trust ourselves. The "
            "blindfolds symbolise letting go of fear, expectations and every outside distraction. Manes fly, "
            "hooves kick up the earth, and still they move forward together. Sometimes the strongest thing we "
            "can do is keep going without knowing exactly where life will take us. A powerful statement piece "
            "for any space that needs a little courage."
        ),
    ),
    dict(
        no=30, name="Golden Leaf Diptych", title="Golden Harmony", src="Golden Leaf Diptych - source.jpeg",
        size=(12, 16),
        # photographed stacked and lying on opposite sides: top panel turns clockwise (left),
        # bottom panel anticlockwise (right) so arches stand upright and the green arcs meet in the middle
        rotates=[-90, 90],
        panels=[
            [(11.4, 4.0), (89.8, 5.0), (89.2, 48.5), (11.8, 48.4)],
            [(11.6, 51.1), (89.2, 51.0), (89.5, 94.3), (11.8, 95.1)],
        ],
        trim=[(1.2, 1.2, 1.2, 1.2), (1.2, 1.2, 1.2, 1.2)],
        scene="sofa", wall=(236, 228, 214),
        tagline="Nature, cast in gold...",
        story=(
            "Two panels, one quiet conversation. Golden Harmony brings together sculpted gold leaves, "
            "sage-green arches, terracotta curves and swirling sun-like circles, all raised from the canvas "
            "in rich, hand-built texture. On each panel a golden branch rises from the earth towards a "
            "glowing sun, and the two mirror and complete each other when hung side by side, the green "
            "arches meeting in the middle. Antique gold, soft ivory and earthy tones catch the light from every angle and "
            "shift as the day moves on. A warm, elegant set for a living room, entryway or dining wall that "
            "deserves a touch of nature and luxury."
        ),
    ),
]


# --- Crop clean-up pass (v1.1) ---------------------------------------------------------------
# trim: extra % shaved per edge (top, right, bottom, left) after warping; default is 1% all round.
#       For panel sets, one tuple per panel, in final (hanging) orientation.
# patches: clone-stamp fixes on the source photo, ((x0, y0, x1, y1) src box %, (x, y) dest %).
CROP_FIXES = {
    1: dict(trim=[(1.0, 1.0, 2.0, 3.0), (1.0, 1.0, 1.5, 2.0), (1.5, 1.0, 1.0, 2.0)]),
    2: dict(trim=(1.5, 1.0, 1.5, 1.0)),
    3: dict(trim=(1.0, 1.2, 1.0, 1.0)),
    4: dict(trim=(1.0, 1.8, 1.5, 1.0)),
    5: dict(
        panels=[
            [(8.2, 27.8), (36.5, 27.8), (36.5, 61.5), (8.2, 61.5)],
            [(38.4, 27.4), (63.2, 27.4), (63.2, 61.8), (38.4, 61.8)],
            [(64.0, 27.6), (92.0, 27.6), (92.0, 61.8), (64.0, 61.8)],
        ],
        # the styled photo's book overlaps panel 1's bottom-left corner: rebuild it from the
        # plain texture just to its right
        patches=[((14.0, 57.6, 20.0, 61.9), (8.0, 57.6))],
        trim=[(1.0, 1.0, 1.0, 1.0), (1.0, 1.5, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0)],
    ),
    6: dict(trim=(1.0, 1.0, 2.2, 1.0)),
    7: dict(quad=[(1.0, 1.2), (96.2, 1.2), (99.0, 97.8), (1.0, 98.6)]),
    8: dict(trim=(1.5, 1.5, 1.0, 1.0)),
    9: dict(trim=(1.5, 1.5, 1.0, 1.0)),
    # a finger covers the bottom-left corner: clone plain dark canvas over it, then crop to the canvas
    10: dict(
        quad=[(4.4, 3.6), (96.2, 2.8), (95.8, 95.8), (3.6, 95.4)],
        patches=[((8.9, 85.5, 14.6, 96.0), (3.2, 85.5))],
    ),
    11: dict(trim=(1.2, 2.2, 1.0, 1.0)),
    14: dict(trim=(1.0, 1.0, 1.3, 1.0)),
    15: dict(quad=[(1.6, 9.6), (96.8, 9.8), (96.6, 75.6), (1.6, 75.8)]),
    16: dict(trim=(1.2, 1.0, 1.5, 1.5)),
    18: dict(trim=(1.3, 1.0, 1.5, 2.0)),
    19: dict(trim=(1.3, 1.5, 1.0, 1.0)),
    21: dict(trim=(1.0, 1.5, 1.0, 1.0)),
    22: dict(quad=[(8.2, 10.0), (89.6, 9.8), (93.6, 93.0), (8.8, 94.4)]),
    24: dict(trim=(1.0, 1.5, 1.0, 1.0)),
    25: dict(trim=(1.0, 1.5, 1.0, 1.0)),
    26: dict(trim=(1.8, 1.0, 1.5, 1.0)),
    27: dict(trim=[(2.0, 1.0, 1.0, 2.3), (1.8, 1.0, 1.0, 1.0), (1.0, 1.0, 1.5, 1.8)]),
    28: dict(trim=(1.2, 1.2, 1.2, 1.2)),
}
for _a in ART:
    _a.update(CROP_FIXES.get(_a["no"], {}))

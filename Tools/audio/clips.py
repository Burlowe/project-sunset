"""What was asked of the sound generator (OpenAI Sound): run -> clip -> (seconds, description). The takes land in SourceArt/Audio/_raw/codex/<run>/<clip>.wav.
usage: clips.py <run>      writes the prompt to stdout
"""
import sys

HEAD = '''Use the Sound plugin (skill generate-audio) to make {n} sound clips for a video game. Save the finished WAV files in the current folder with exactly the names given below. Only the WAV files are needed: no MP3 copies, no players. Do not use the web or other apps, and do not write code that synthesises or processes sound. Keep signed links private. Do not create or save any voice. None of the clips contains speech or music unless its description asks for it. Nobody can answer questions during this run, so decide small things yourself within these limits. Make each clip once; replace a clip at most once and only if it clearly misses its description.
'''
TAIL = '''
If something is blocked, limited or fails, do not try to get round it: save the clips that are ready and say so. At the end print one line per file: name, duration, sample rate, channels, what you really hear in it in a few words, and any problem.
'''
ONE = 'Each one is separate and complete, with at least one second of silence after it. Close, dry recording without room echo or background noise.'
EVEN = 'The level and the density stay the same from the first to the last second, without fades, so that it can loop.'
ENG = 'Clean outdoor recording two metres from the car, dry, no other sounds.'

RUNS = {
    'r01': {
        'crowd': (40, 'The murmur of about fifty people sitting at the tables of a pavement cafe on a warm evening, heard from ten metres away: many overlapping relaxed conversations, no single voice stands out, no word can be understood, now and then a soft laugh. No music, no traffic, no crockery. ' + EVEN),
        'frogs': (40, 'Small tree frogs calling at night in a wet subtropical garden after rain: a loose chorus of short chirping croaks, a few near, most farther away, each with its own rhythm. Night air, no crickets, no water, no voices. ' + EVEN),
        'shift': (12, 'Seven times the gear lever of a car is moved quickly into the next gear: a short mechanical click and clunk of metal linkage and plastic knob, heard from the driver seat, engine off. ' + ONE),
        'lock': (12, 'Five times the central locking of a modern car is switched by remote: all door locks snap at nearly the same moment with one short solid mechanical clunk, heard one metre from the door. No electronic beep, no horn. ' + ONE),
        'breath_m': (16, 'A fit man in his thirties out of breath after a long sprint: seven separate short heavy breaths through the open mouth, each an exhale with a little throat in it. No words. ' + ONE),
        'grunt_m': (16, 'Eight different short effort grunts of one man in his thirties, as when he throws a punch, lifts something heavy or is pushed: "hngh", "uh", "hah". Under half a second each. No words. ' + ONE),
        'grunt_f': (16, 'Eight different short effort grunts of one woman in her thirties, as when she lifts something heavy or is pushed: "hngh", "uh", "ah". Under half a second each. No words. ' + ONE),
    },
    'r02': {f'{w}_{k}': (6, t % c + ' ' + ENG) for w, t in (('start', 'The driver turns the key of %s: the starter motor cranks for about 0.7 seconds, the engine catches, revs up briefly and settles to a steady idle that runs until the end of the clip.'), ('stop', '%s idles steadily for two seconds, then the ignition is switched off: the engine dies within half a second with a last shake of the body and a faint tick of metal, then silence.'))
            for k, c in (('small4', 'a small four cylinder petrol hatchback'), ('sedan', 'a quiet modern four cylinder saloon car'), ('v8', 'a sports car with a big V8 and a deep loud exhaust'), ('diesel', 'a diesel delivery van'))},
    'r03': {
        'door_close': (14, 'Six times the front door of a modern saloon car is shut from outside, from gentle to firm: solid low thump of the panel with the latch click inside it. ' + ONE),
        'door_open': (12, 'Five times the front door of a modern saloon car is opened from outside: handle, latch release, rubber seal letting go, a soft movement of the hinge. ' + ONE),
        'crash_small': (16, 'Six light car bumps at parking speed: bumper plastic and thin sheet metal are dented with a short dull crunch, no glass. ' + ONE),
        'crash_medium': (18, 'Four car collisions at city speed: a heavy body thump, sheet metal crumpling, a headlight breaking, a few small pieces falling on asphalt. ' + ONE),
        'crash_large_a': (6, 'One violent head-on car crash at high speed: enormous deep impact at the very start, long crumpling and tearing of metal, the windscreen bursting, glass and parts raining on asphalt, a hubcap rolling away. Dry, outdoors, no voices, no engine, no skid before it.'),
        'crash_large_b': (6, 'One violent crash of a car into a concrete wall at high speed: enormous deep impact at the very start, the front folding with grinding metal, windows shattering, fragments scattering and settling. Dry, outdoors, no voices, no engine, no skid before it.'),
        'glass': (14, 'Four times a car side window is smashed: a sharp crack, then hundreds of small pieces of safety glass spilling onto asphalt. ' + ONE),
        'scrape': (12, 'The side of a car scrapes along a concrete wall without stopping: continuous harsh grinding of sheet metal with some groaning of the panel. Close, dry, no engine. ' + EVEN),
    },
    'r04': {
        'crash_large_c': (6, 'A car hits the side of another car at very high speed: enormous dull impact at the very start, sheet metal folding and tearing, side windows bursting, pieces of trim and glass sliding over the asphalt. Dry, outdoors, no voices, no engine, no skid before it.'),
        'squeal': (12, 'A car drives a tight circle on dry asphalt at the limit of grip: the front tyres squeal without a break, a singing, slightly wavering rubber screech with scrubbing under it. No engine, no brakes, no impact. ' + EVEN),
        'skid': (10, 'A car with locked wheels slides over dry asphalt: one long harsh tyre screech, rough and lower than a cornering squeal, with a trace of judder. No engine, no impact. ' + EVEN),
        'chirp': (14, 'Six short tyre chirps of a car on dry asphalt, each 0.3 to 0.6 seconds: the wheels lock for a moment or spin briefly when starting off. No engine. ' + ONE),
        'kerb': (14, 'Seven times a car wheel hits a kerb stone or a deep pothole at town speed: a dull heavy thump of tyre and suspension with a little rattle of the car body, heard from inside the car. ' + ONE),
        'handbrake': (12, 'Six times the handbrake lever of a car is pulled up hard: quick ratchet clicks ending in a firm stop, heard from the driver seat, engine off. ' + ONE),
        'horn_small': (5, 'The horn of a small cheap city car is pressed and held without a break: one single slightly nasal electric disc horn note around 440 Hz. Outdoors, five metres away, dry. ' + EVEN),
        'horn_sedan': (5, 'The horn of a saloon car is pressed and held without a break: two electric disc horns sounding together as a third, around 400 and 500 Hz. Outdoors, five metres away, dry. ' + EVEN),
        'horn_truck': (5, 'The horn of a delivery truck is pressed and held without a break: two low electric trumpet horns together, around 260 and 330 Hz, broad and loud. Outdoors, five metres away, dry. ' + EVEN),
    },
    'r05': {
        'wail': (30, 'An electronic American police siren in wail mode: one tone that glides slowly up and down between about 500 and 1500 Hz, one rise and fall every five seconds, perfectly regular, through a compression horn speaker. Outdoors, ten metres away, the car stands still, no echo, no engine, no other sounds. ' + EVEN),
        'yelp': (12, 'An electronic American police siren in yelp mode: a tone that sweeps quickly up and down between about 500 and 1500 Hz, three sweeps a second, perfectly regular, through a compression horn speaker. Outdoors, ten metres away, the car stands still, no echo, no engine, no other sounds. ' + EVEN),
        'blast': (12, 'Five times the officer in a police car presses the air horn button of the electronic siren: a short rough low buzzing blast of half a second. Outdoors, ten metres away. ' + ONE),
        'pops': (14, 'Eight times unburnt fuel pops in the hot exhaust of a sports car when the driver lifts off: single short cracks and crackling double bangs, close behind the tailpipe. No steady engine tone. ' + ONE),
        'pain_m': (18, 'Eight different short reactions of one man in his thirties who is hit in a film fight: winded gasps and grunts, "ugh", "agh", "oof". Under 0.7 seconds each. No words, no screaming. ' + ONE),
        'pain_f': (18, 'Eight different short reactions of one woman in her thirties who is hit in a film fight: winded gasps and grunts, "ugh", "ah", "oof". Under 0.7 seconds each. No words, no screaming. ' + ONE),
    },
    'r06': {
        'punch': (16, 'Eight different fist hits to the body in a film fight: a dull thud on flesh and clothing with a short slap in it, realistic, not exaggerated. ' + ONE),
        'punch_heavy': (14, 'Five very heavy punches or kicks to the body in a film fight: deep meaty impact, clothing, weight behind it. ' + ONE),
        'punch_metal': (12, 'Five times a fist hits the door panel of a car: dull boomy sheet metal thud with a short rattle. ' + ONE),
        'block': (12, 'Six times a punch is stopped by a raised forearm in a jacket sleeve: a short dry smack of arm on arm with cloth, lighter than a body hit. ' + ONE),
        'body_fall': (18, 'Five times a clothed grown man falls to the ground and stays there: knees or hip first, then torso and arms on pavement, soft heavy thumps and cloth, no voice. ' + ONE),
        'body_hit': (14, 'Four times a slow car strikes a crash test dummy: a dull thump of a body against bumper and bonnet, plastic and sheet metal flexing, no glass, no voice, no engine. ' + ONE),
        'land': (14, 'Six times a man in trainers jumps down from two metres and lands on concrete with both feet: short heavy double slap of the soles and a little cloth. ' + ONE),
        'whoosh': (12, 'Seven different fast swings of an arm or a leg through the air close to the microphone: short soft airy whooshes without any impact. ' + ONE),
    },
    'r07': {f'step_{k}': (16, f'A man in trainers walks {t}: ten single footsteps at an even walking pace, one every 1.5 seconds, every step a little different, heel and then ball of the foot clearly heard, silence between the steps. Very close to the shoes, dry, no room echo, no wind, no other sounds.')
            for k, t in (('concrete', 'on a smooth concrete pavement'), ('asphalt', 'on a rough asphalt road'), ('sand', 'through dry loose beach sand'), ('grass', 'over a short dry lawn'), ('wood', 'on the planks of a wooden boardwalk with hollow space below'), ('metal', 'on a steel grating platform'), ('water', 'through ankle-deep shallow water'), ('gravel', 'on loose gravel'))},
    'r08': {
        'sea_a': (60, 'Small waves breaking on a wide sandy beach on a calm evening, heard from the water line: every six to ten seconds a wave rises, breaks, runs up the sand with foam hissing and drains back. No gulls, no people, no wind noise. ' + EVEN),
        'sea_far': (60, 'The low steady roar of the surf along a long ocean beach, heard from two hundred metres inland: soft broad swells melting into each other, no single breaking wave stands out. No birds, no people, no wind noise in the microphone. ' + EVEN),
        'city_day': (60, 'The background of a warm coastal American town by day from a quiet side street: soft wide hum of distant traffic, now and then a car passing far away, faint air conditioning. No horns, no sirens, no voices, no birds, no music. ' + EVEN),
        'city_night': (60, 'The background of a warm coastal American town late at night from an empty street: very soft distant traffic, a single far car now and then, faint electric hum. No horns, no sirens, no voices, no insects, no music. ' + EVEN),
        'gulls': (24, 'Seven separate calls of herring gulls flying over a beach at different distances: short laughing series and single long cries. No waves, no wind, no other birds. ' + ONE.replace('Close, dry recording', 'Clean recording')),
        'marina': (40, 'A small marina on a calm day: water lapping against boat hulls, ropes and fenders creaking softly, now and then a halyard ticking on a mast. No engines, no gulls, no voices. ' + EVEN),
    },
    'r09': {
        'rain_street': (40, 'Heavy summer rain falling on an asphalt street and pavements, heard while standing in it: dense broad hiss with many single splashes on the wet ground. No thunder, no traffic, no gutter, no umbrella. ' + EVEN),
        'rain_roof': (40, 'Heavy rain on the roof of a car, heard from inside the parked car with closed windows: dense drumming of drops on sheet metal and glass. No thunder, no wipers, no engine. ' + EVEN),
        'rain_leaves': (40, 'Heavy summer rain falling on the big leaves of a palm garden: soft dense pattering on foliage. No thunder, no traffic, no birds. ' + EVEN),
        'thunder_near_a': (12, 'One lightning strike very close: a tearing crack at the very start, then a huge boom that rolls away for ten seconds. No rain, no wind.'),
        'thunder_near_b': (12, 'One lightning strike about two hundred metres away: a sharp double crack at the very start and heavy rumbling that dies away over ten seconds. No rain, no wind.'),
        'thunder_far_a': (14, 'One distant thunder: low soft rolling rumble in several waves that swells and dies away over twelve seconds. No crack, no rain, no wind.'),
        'thunder_far_b': (14, 'One long distant thunder from several kilometres away: deep uneven grumbling that begins softly, peaks once and fades out. No crack, no rain, no wind.'),
        'palm': (40, 'The stiff leaves of tall palm trees rustling and clattering in a steady warm sea breeze. No birds, no waves, no insects, no voices. ' + EVEN),
    },
    'r10': {
        **{f'v8_{i}': (8, f'A sports car with a big naturally aspirated V8 on a chassis dynamometer, recorded close behind the exhaust: the engine holds {t} without the slightest change of speed, throttle open, under load. One constant pitch from the first to the last second. Dry, no tyre noise, no wind, no other sounds. ' + EVEN)
           for i, t in ((1, 'a slow lumpy idle of about 750 rpm'), (2, 'about 1500 rpm, a low burbling note'), (3, 'about 2400 rpm, a full round growl'), (4, 'about 3500 rpm, a hard loud note'), (5, 'about 5000 rpm, a high roaring note'), (6, 'about 6800 rpm just below the limiter, a screaming note'))},
        'v8_up': (60, 'A sports car with a big naturally aspirated V8 on a chassis dynamometer, recorded close behind the exhaust: one single very slow pull under full load in one gear, the engine speed rises perfectly evenly from 1000 to 6800 rpm over the whole minute. No gear change, no lift, no tyre noise, no wind, dry, constant distance.'),
        'v8_down': (60, 'A sports car with a big naturally aspirated V8 on a chassis dynamometer, recorded close behind the exhaust: one single very slow coast down in one gear with the throttle closed, the engine speed falls perfectly evenly from 6800 to 1000 rpm over the whole minute, thin hollow overrun sound with a little burble. No gear change, no throttle, no tyre noise, no wind, dry, constant distance.'),
    },
    # steady speeds came out as six different cars, so: one pull and one coast down of each car, from which takes could cut loops at any engine speed
    'r11': {f'{w}_{k}': (22, (f'{c} on a chassis dynamometer, recorded close behind the exhaust: one single even full throttle pull in one gear, the engine speed climbs steadily from idle to the red line over twenty seconds, the pitch glides up without a step. ' if w == 'pull' else f'{c} on a chassis dynamometer, recorded close behind the exhaust: the driver closes the throttle at the red line and lets the car coast down in gear, the engine speed falls steadily to idle over twenty seconds, the pitch glides down without a step, overrun sound, no throttle. ') + 'Even loudness, no gear change, no tyre noise, no wind, no turbo flutter, no voices, dry, constant distance.')
            for k, c in (('v8', 'A sports car with a big naturally aspirated V8'), ('sedan', 'A modern six cylinder saloon car with a quiet smooth exhaust'), ('small4', 'A small old four cylinder hatchback with a slightly raspy exhaust'), ('diesel', 'A four cylinder diesel delivery van')) for w in ('pull', 'coast')},
    'r12': {
        'roll_asphalt': (20, 'Tyres of a car rolling on dry asphalt at a constant 60 km/h with the engine switched off: steady dense tread noise, a soft hum below it. Microphone low behind the wheel. No engine, no wind, no bumps, no squeal, no other cars. ' + EVEN),
        'roll_gravel': (16, 'Tyres of a car rolling slowly over loose gravel at a constant speed, engine off: continuous crunching and small stones hitting the wheel arch. No engine, no wind, no voices. ' + EVEN),
        'roll_sand': (16, 'Tyres of a car rolling through dry sand at a constant speed, engine off: continuous soft hissing and grinding of grains, muffled. No engine, no wind, no voices. ' + EVEN),
        'wind_car': (20, 'Wind rushing around a fast car, heard from inside with closed windows: steady broad airy roar with slight buffeting. No engine, no tyres, no rain, no whistling. ' + EVEN),
        'splash': (16, 'Four times a man falls or jumps into deep calm water from low height: heavy splash, spray falling back, bubbles. No voice, no waves. ' + ONE),
        'explosion': (8, 'One car exploding fifty metres away in a street: a sharp enormous bang at the very start, deep pressure boom, fireball roar, then pieces of metal and glass raining on asphalt for some seconds. No voices, no alarm, no second explosion.'),
        'birds': (30, 'Eight separate songs and calls of small birds in a subtropical garden in the morning, each by one bird, five metres away: mockingbird phrases, cardinal whistles, short chirps, every one different. No insects, no wind, no waves, no other birds behind it. ' + ONE),
        'cicadas': (30, 'Cicadas in tall trees on a very hot afternoon: a dense dry buzzing chorus that swells very slightly, some nearer, some farther. No birds, no crickets, no wind, no voices. ' + EVEN),
    },
    'r13': {
        'garage_repair': (6, 'Mechanic at work on a car in a small workshop for five seconds: a pneumatic impact wrench tightens three wheel nuts, then a metal tool is laid down on a steel bench. Short room, no voices, no music.'),
        'garage_paint': (6, 'A spray gun paints a car door in a small workshop: three even strokes of hissing compressed air and paint with short pauses. Short room, no voices, no music.'),
        'smash': (18, 'Six times a car knocks down light street furniture: a wooden bench, a plastic bin, a cafe chair, a crate, a sign, a fence board, each breaking with splintering and rattling pieces that settle at once. No engine, no glass, no voices. ' + ONE),
        'clang': (16, 'Five times a car bumper hits a hollow steel lamp post or a metal traffic sign: loud ringing metallic clang with a long decaying hum. No engine, no glass, no voices. ' + ONE.replace('one second', 'two seconds')),
        'step_tile': (16, 'A man in trainers walks on smooth ceramic tiles in a quiet shop: ten single footsteps at an even walking pace, one every 1.5 seconds, every step a little different, light rubber squeak now and then, silence between the steps. Very close to the shoes, no echo, no other sounds.'),
        'cloth': (14, 'Seven short quick movements of a man in a cotton shirt and light jacket: rustle of fabric while an arm swings or the body turns, each under half a second. ' + ONE),
        'climb': (18, 'Six times a man vaults over a low wall or pulls himself up a ledge: both palms slap on concrete, cloth rubs over the edge, a shoe scrapes. No voice. ' + ONE),
        'land_soft': (14, 'Six times a man in trainers jumps down from one metre and lands with both feet in dry beach sand: dull soft thud with a short spray of sand. ' + ONE),
    },
}


def prompt(run):
    c = RUNS[run]; return HEAD.format(n=len(c)) + '\n'.join(f'{i}. {k}.wav, {s} s: {t}' for i, (k, (s, t)) in enumerate(c.items(), 1)) + TAIL
def find(clip): k = clip.split('~')[0]; return next(((r, *c[k]) for r, c in RUNS.items() if k in c), None)        # name~1: a second take of the same request


if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf8', newline='\n'); print(prompt(sys.argv[1]))

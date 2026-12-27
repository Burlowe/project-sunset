"""Music made on this PC by ACE Music v1 Flash in ComfyUI (installed models only). Every turn goes through the queue:
  python Tools/heavy.py --name comfy_music --timeout 460 --wait 6000 -- $PY Tools/audio/compose.py next 2      the next two missing takes
  python Tools/audio/compose.py list                                                                        what exists
Takes: SourceArt/Audio/_raw/compose/<id>.flac (48 kHz stereo) with <id>.txt (plan and score the model wrote). The models are unloaded at the end.
Titles, cutting and loops: takes.py. All descriptions are our own; no artist, song or label is named or imitated.
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'art'))

OUT = os.path.join(HERE, '..', '..', 'SourceArt', 'Audio', '_raw', 'compose')
PRO = 'Production: finished, clean, wide stereo mix with a firm centred low end, no distortion, no crowd noise. Instrumental, no vocals, no spoken words.'
VOX = 'Production: finished, clean, wide stereo mix with a firm centred low end, vocals clear and in front, no distortion, no crowd noise.'
#  id -> (seconds, seed, caption, lyrics)
TRACKS = {
    # ---- Gün Batımı FM: synthwave for the drive into the sunset
    'sunset_1': (165, 11, f'''Instrumental synthwave for driving along the ocean at sunset, 100 BPM, 4/4, A minor.
Lead is a warm analogue saw synthesizer with slow vibrato that carries one simple, singable eight-bar melody. Under it a pulsing eighth-note analogue bass, wide chorused pads, a bright arpeggio and glassy electric piano stabs.
Drums: deep round kick, big gated snare on two and four, steady closed hats, tom fills into each new part.
Form: filtered arpeggio intro of eight bars, bass and drums enter, main melody, a lighter middle part with electric piano alone, the main melody again an octave higher with a second harmony voice, calm outro on pads.
Mood: nostalgic, confident, warm evening light. {PRO}''', ''),
    'sunset_2': (160, 23, f'''Instrumental midtempo synthwave for a night drive under neon signs, 88 BPM, 4/4, F sharp minor.
Lead is a soft glassy synthesizer bell doubled by a breathy synth flute; answering phrases come from a clean chorused electric guitar. Slow sidechained pads, a deep sustained analogue bass, a quiet sixteenth-note arpeggio in the right channel.
Drums: heavy slow kick, wide gated snare, shaker, sparse electronic toms.
Form: pads and distant guitar, groove enters, theme, second theme with guitar, breakdown with only bass and arpeggio, full return, fade on the guitar figure.
Mood: lonely, elegant, wet streets after rain. {PRO}''', ''),
    'sunset_3': (165, 37, f'''Upbeat retro synth-pop song, 112 BPM, 4/4, D major, English-language vocals.
A warm, slightly husky male tenor sings close to the microphone, doubled in the choruses, with airy female backing harmonies.
Instrumentation: bouncing octave synth bass, bright polyphonic synth chords, a short brass-like synth hook, clean funk guitar scratches, gated drums and claps.
Form: hook intro, verse, chorus, verse, chorus, a synthesizer solo of eight bars, last chorus, short ending on the hook.
Mood: open window, sea air, a town that wakes up at dusk. {VOX}''', '''[Intro]

[Verse 1]
Salt on the dashboard, sand on the floor
Radio humming by the hotel door
Palm trees are leaning to look at the sky
Orange and violet and nowhere to hide

[Chorus]
Hold on to the evening, don't let it go down
We're one more light in a sunset town
Turn it up slowly, the water is wide
Hold on to the evening, ride by my side

[Verse 2]
Ferry lights blinking on the edge of the bay
Everyone's leaving but I'm gonna stay
Windows are open, the engine is warm
You still taste like summer after a storm

[Chorus]
Hold on to the evening, don't let it go down
We're one more light in a sunset town
Turn it up slowly, the water is wide
Hold on to the evening, ride by my side

[Instrumental Solo]

[Chorus]
Hold on to the evening, don't let it go down
We're one more light in a sunset town

[Outro]
Sunset town'''),
    # ---- Radio Candela: latin-flavoured house
    'candela_1': (165, 41, f'''Instrumental latin house for a street party at night, 124 BPM, 4/4, D minor.
A real upright piano plays a syncopated montuno; muted trumpets and a trombone answer with short riffs; a round electric bass plays an anticipated tumbao line.
Percussion: congas, timbales, guiro, cowbell and claves over a solid four-on-the-floor house kick, open hats on the off-beat and a clap on two and four.
Form: percussion intro, piano enters, full groove, trumpet theme, a break with congas and bass alone, riser, full groove with brass and theme, percussion outro.
Mood: hot, playful, proud. {PRO}''', ''),
    'candela_2': (165, 53, f'''Instrumental deep latin house for a beach terrace at sunset, 118 BPM, 4/4, E minor.
A nylon-string guitar plays a warm bossa-like rhythm and a simple lyrical melody; a flugelhorn answers softly; Rhodes chords, a deep smooth sub bass.
Percussion: soft four-on-the-floor kick, shaker, bongos, rim clicks, light timbale fills.
Form: guitar and shaker, kick and bass enter, guitar theme, flugelhorn theme, breakdown with Rhodes, both themes together, soft ending.
Mood: relaxed, sensual, warm wind. {PRO}''', ''),
    'candela_3': (165, 67, f'''Latin dance-pop with house drums, 122 BPM, 4/4, G minor, Spanish-language vocals.
A lively young female lead with a warm chest voice, answered by a small mixed group in call and response in the choruses.
Instrumentation: montuno piano, plucked bass, bright trumpets in pairs, congas and guiro, four-on-the-floor kick with claps, a filtered synth chord in the breaks.
Form: trumpet hook, verse, chorus, verse, chorus, a conga and piano break, last chorus, ending on the trumpet hook.
Mood: joyful, teasing, a whole street dancing. {VOX}''', '''[Intro]

[Verse 1]
Baja la calle con luz de farol
Huele a café, a verano y a sol
Suena un tambor en el viejo portal
Todo mi barrio ya quiere bailar

[Chorus]
Candela, candela, la noche se enciende
Candela, candela, tu risa me prende
Ven, dame la mano, no mires atrás
Que cuando amanezca bailamos más

[Verse 2]
Sube la luna detrás del hotel
Lleva la brisa sabor a clavel
Dicen que mañana va a llover
Pues esta noche no quiero volver

[Chorus]
Candela, candela, la noche se enciende
Candela, candela, tu risa me prende
Ven, dame la mano, no mires atrás
Que cuando amanezca bailamos más

[Instrumental Break]

[Chorus]
Candela, candela, la noche se enciende
Candela, candela, tu risa me prende

[Outro]
Candela'''),
    # ---- Gelgit Radyo: slow lo-fi
    'gelgit_1': (155, 71, f'''Instrumental lo-fi hip hop for a rainy porch by the sea, 76 BPM, 4/4 with a lazy swing, B flat major.
A soft detuned electric piano plays rich seventh and ninth chords; a nylon guitar picks a small melody; a warm round bass, dusty boom-bap drums with brushed snare and soft kick, faint vinyl crackle.
Form: piano alone, drums and bass enter, guitar melody, a section with a muted trumpet far away, return of the guitar, quiet ending on the piano.
Mood: sleepy, kind, half remembered. {PRO}''', ''),
    'gelgit_2': (155, 83, f'''Instrumental lo-fi jazz beat for a late night cafe, 82 BPM, 4/4 with swing, D flat major.
A felt upright piano recorded very close plays a gentle melody with small grace notes; a vibraphone answers; an upright bass walks slowly; soft kick, rim clicks and brushed hats sit a little behind the beat, tape hiss.
Form: piano theme, vibraphone theme, a pause with bass and brushes, both together, slow ending.
Mood: tender, a little tired, streetlight through a window. {PRO}''', ''),
    'gelgit_3': (155, 97, f'''Instrumental slow chillhop with a surf guitar touch, 70 BPM, 4/4, E major.
A clean electric guitar with spring reverb and slow tremolo plays a drifting melody over warm organ chords and a deep mellow bass; lazy drums with a loose snare, a wooden shaker, soft kalimba notes.
Form: guitar and organ, beat enters, theme, kalimba part, theme with a second guitar in thirds, fading ending.
Mood: low tide, empty beach, first light. {PRO}''', ''),
    # ---- the game itself
    'menu': (150, 103, f'''Instrumental main theme of an open world adventure in a seaside town, 84 BPM, 4/4, D major.
A warm analogue synthesizer lead states one memorable, hopeful eight-bar melody over wide pads, clean chorused electric guitar arpeggios, felt piano, a deep soft bass and slow, spacious electronic drums. Later a small string section joins and repeats the melody.
Form: pads and guitar, the melody quietly on piano, the full theme with drums, a calmer bridge, the theme with strings, back to pads and guitar as at the beginning.
Mood: horizon, promise, a little melancholy. {PRO}''', ''),
    'club': (120, 109, f'''Instrumental peak-time club track, melodic tech house, 126 BPM, 4/4, A minor.
A punchy four-on-the-floor kick, rolling off-beat bass, crisp hats, claps, a hypnotic plucked synthesizer riff of two bars that slowly opens its filter, short vocal-like synth stabs, dark pads.
Form: steady groove throughout with small changes every eight bars, no breakdown longer than four bars, no fade out.
Mood: dark room, strobe lights, energy. {PRO}''', ''),
    'pursuit': (120, 127, f'''Instrumental chase music for a video game, driving electronic action score, 140 BPM, 4/4, C minor.
A relentless sixteenth-note analogue bass pulse, tight breakbeat drums with big toms, staccato low strings, short brass stabs, a tense rising synthesizer motif of four notes, metallic percussion.
Form: full energy from the first bar to the last with small changes every eight bars, no intro, no breakdown, no fade out.
Mood: danger, speed, sirens behind you. {PRO}''', ''),
}


def graph(cap, lyr, sec, seed):
    from comfy import N
    return {'c': N('CheckpointLoaderSimple', ckpt_name='ace_music_v1_flash_int8_convrot.safetensors'),
            's': N('AceMusicFlashGenerateABC', clip=['c', 1], caption=cap, lyrics=lyr, duration=float(sec), seed=seed, max_abc_tokens=8192, plan_mode='generate'),
            't': N('TextEncodeAceMusicFlash', **{'clip': ['c', 1], 'caption': cap, 'lyrics': lyr, 'duration': float(sec), 'seed': seed, 'use_abc': False, 'plan_mode': 'use supplied plan', 'plan_mode.plan': ['s', 1], 'abc': ['s', 0]}),
            'l': N('EmptyAceMusicFlashLatentAudio', seconds=['t', 1], batch_size=1), 'z': N('ConditioningZeroOut', conditioning=['t', 0]),
            'k': N('KSampler', model=['c', 0], seed=seed, steps=15, cfg=1.0, sampler_name='ab3', scheduler='simple', positive=['t', 0], negative=['z', 0], latent_image=['l', 0], denoise=1.0),
            'd': N('VAEDecodeAudio', samples=['k', 0], vae=['c', 2]), 'o': N('SaveAudioAdvanced', audio=['d', 0], filename_prefix='project_sunset/music', format='flac'),
            'p': N('PreviewAny', source=['s', 1]), 'q': N('PreviewAny', source=['s', 0])}


def make(want):
    import comfy
    try:
        for i in want:
            name, take = (i.split('+') + ['0'])[:2]; sec, seed, cap, lyr = TRACKS[name]
            try:
                o, t = comfy.run(graph(cap, lyr, sec, seed + 1000 * int(take)), 430); f = next(x for v in o['o'].values() if isinstance(v, list) for x in v if isinstance(x, dict) and 'filename' in x); comfy.fetch(f, os.path.join(OUT, i + '.flac'))
                open(os.path.join(OUT, i + '.txt'), 'w', encoding='utf8').write('\n\n'.join(str(x) for k in 'pq' for x in o.get(k, {}).get('text', []))); print(f'OK {i} {t:.0f} s', flush=True)
            except Exception as e: print(f'ERROR {i}: {type(e).__name__} {str(e)[:900]}', flush=True); break
    finally: comfy.free()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); have = [f[:-5] for f in os.listdir(OUT) if f.endswith('.flac')]; todo = [t for t in TRACKS if t not in have]; again = os.path.join(OUT, 'again.txt')      # again.txt: further takes, one "id+number" a line
    if os.path.exists(again): todo += [q for q in open(again).read().split() if q not in have]
    if sys.argv[1] == 'next':
        # several turns may wait in the queue at once: each takes what is missing when its turn comes
        w = todo[:int(sys.argv[2])]; print('making', w); make(w)
    else: print('have', have, '\ntodo', todo)

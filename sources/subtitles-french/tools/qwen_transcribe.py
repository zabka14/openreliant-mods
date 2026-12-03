"""qwen_transcribe.py <wav dir> <out.json> [names...]: cues for each recording, by Silero VAD, then
Qwen3-ASR with the game's proper names as context, then Qwen3-ForcedAligner for the words' times.

The VAD keeps the stretches of speech, merged across short pauses into pieces under 25 s. Each
piece is transcribed and aligned; its words are grouped into cues that end at a sentence's end, or
before they grow too long to show."""
import json, os, re, sys
import numpy as np, soundfile, torch
from silero_vad import get_speech_timestamps, load_silero_vad
from qwen_asr import Qwen3ASRModel

wav_dir, out = sys.argv[1], sys.argv[2]
names = sys.argv[3:] or sorted(f[:-4] for f in os.listdir(wav_dir) if f.endswith('.wav'))
done = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else {}
LANGUAGE = os.environ.get('ASR_LANGUAGE', 'French')
CONTEXT = open(os.environ['ASR_CONTEXT'], encoding='utf-8').read() if os.environ.get('ASR_CONTEXT') else ''
RATE = 16000
MERGE_GAP = 0.6      # pauses shorter than this stay inside one piece, in seconds
LONGEST_PIECE = 25.0
LONGEST_CUE = 110    # letters

vad = load_silero_vad()
asr = Qwen3ASRModel.from_pretrained(
    'Qwen/Qwen3-ASR-1.7B', dtype=torch.bfloat16, device_map='cuda:0', max_inference_batch_size=4,
    forced_aligner='Qwen/Qwen3-ForcedAligner-0.6B',
    forced_aligner_kwargs=dict(dtype=torch.bfloat16, device_map='cuda:0'))

def pieces(wave):
    """The speech of `wave` as (start, end) in samples, pauses under MERGE_GAP merged."""
    spans = get_speech_timestamps(torch.from_numpy(wave), vad, sampling_rate=RATE, min_silence_duration_ms=250, speech_pad_ms=150)
    merged = []
    for s in spans:
        if merged and (s['start'] - merged[-1][1]) / RATE < MERGE_GAP and (s['end'] - merged[-1][0]) / RATE < LONGEST_PIECE:
            merged[-1][1] = s['end']
        else:
            merged.append([s['start'], s['end']])
    return merged

def split(sentence):
    """A sentence's words cut into cues of at most LONGEST_CUE letters, of even length, each cut
    after a comma where one lies near the even cut."""
    length = lambda ws: len(' '.join(x[0] for x in ws))
    if length(sentence) <= LONGEST_CUE or len(sentence) < 2: return [sentence]
    parts = -(-length(sentence) // LONGEST_CUE)
    target = length(sentence) / parts
    best, best_score, run = None, None, 0
    for i, w in enumerate(sentence[:-1]):
        run += len(w[0]) + 1
        score = abs(run - target) - (25 if w[0].endswith((',', ';', ':')) else 0)
        if best_score is None or score < best_score: best, best_score = i, score
    return split(sentence[:best + 1]) + split(sentence[best + 1:])

def cues(words, offset):
    """The words, each (text, start, end), grouped into cues: a sentence each, cut where too long."""
    sentences, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r'[.?!…]["»]?$', w[0]):
            sentences.append(cur); cur = []
    if cur: sentences.append(cur)
    out = [c for s in sentences for c in split(s)]
    return [dict(start=round(offset + c[0][1], 2), end=round(offset + c[-1][2], 2), text=' '.join(x[0] for x in c)) for c in out]

def with_punctuation(text, items):
    """The aligner's words with the transcript's punctuation put back: the transcript's words, in
    order, each timed by the aligner's word it matches."""
    spoken = text.split()
    plain = lambda s: re.sub(r'[^\w]', '', s.lower())
    out, i = [], 0
    for word in spoken:
        key = plain(word)
        if not key:
            if out: out[-1] = (out[-1][0] + ' ' + word, out[-1][1], out[-1][2])
            continue
        # The aligner's next words that make up this one.
        start = end = None
        got = ''
        while i < len(items) and len(got) < len(key):
            item = items[i]; i += 1
            if start is None: start = item.start_time
            end = item.end_time
            got += plain(item.text)
        if start is None: start = end = out[-1][2] if out else 0.0
        out.append((word, start, end))
    return out

def leaks(text):
    """Whether `text` recites the context: holds seven of its words in a row."""
    said = re.findall(r'\w+', text.lower())
    context = ' ' + ' '.join(re.findall(r'\w+', CONTEXT.lower())) + ' '
    return any(' ' + ' '.join(said[i:i + 7]) + ' ' in context for i in range(len(said) - 6))

for n in names:
    if n in done: continue
    wave, rate = soundfile.read(os.path.join(wav_dir, n + '.wav'), dtype='float32')
    if wave.ndim > 1: wave = wave.mean(1)
    assert rate == RATE, rate
    segs = []
    for a, b in pieces(wave):
        r = asr.transcribe((wave[a:b], RATE), context=CONTEXT, language=LANGUAGE, return_time_stamps=True)[0]
        # Over music the model can recite its context: then the piece goes again without it.
        if CONTEXT and leaks(r.text):
            r = asr.transcribe((wave[a:b], RATE), context='', language=LANGUAGE, return_time_stamps=True)[0]
            print(f'  {n} at {a / RATE:.1f} s: the context leaked, transcribed again without it', flush=True)
        if not r.text.strip(): continue
        words = with_punctuation(r.text.strip(), r.time_stamps.items if r.time_stamps else [])
        segs += cues(words, a / RATE)
    done[n] = segs
    json.dump(done, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(n, len(segs), flush=True)

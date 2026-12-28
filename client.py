"""Stream question.wav plus silence to Haru in real time; save every event and the audio."""
import asyncio, json, sys, time
from pathlib import Path
import numpy as np
from vllm_omni.clients.duplex import AudioDelta, AudioFormat, DuplexClient, SessionClosed, SessionConfig, TranscriptDelta, read_pcm16_wav, write_pcm16_wav

out, url, model = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
RATE, FRAME, COUNT = 24_000, 3200, 150
pcm = np.frombuffer(read_pcm16_wav(Path(__file__).with_name("question.wav"), sample_rate_hz=RATE), "<i2")
frames = np.zeros((COUNT, FRAME), "<f4"); frames.ravel()[15 * FRAME : 15 * FRAME + len(pcm)] = pcm / 32768
audio, text, events, sent, start = [], [], [], 0, time.monotonic()
all_replies = asyncio.Event()

async def receive(client):
    async for event in client.events():
        raw = {k: (f"<{len(v)} base64 chars>" if k in ("delta", "audio") and len(str(v)) > 200 else v) for k, v in event.raw.items() if k != "session"}
        events.append({"t": round(time.monotonic() - start, 3), "sent": sent, **raw})
        if isinstance(event, TranscriptDelta): text.append(event.text or "")
        elif isinstance(event, AudioDelta):
            audio.append(event.audio)
            if len(audio) == COUNT: all_replies.set()
        if isinstance(event, SessionClosed): return

async def send(client):
    global sent
    for frame in frames:
        await client.append_audio(frame.tobytes()); sent += 1
        await asyncio.sleep(FRAME / RATE)
    await all_replies.wait()
    await client.close()

async def main():
    error = None
    try:
        async with asyncio.timeout(45), DuplexClient(url, model=model, reconnect=None, config=SessionConfig(input_audio=AudioFormat("pcm_f32le", RATE), instructions="You enjoy having a good conversation.", extra_body={"speak_first": True, "seed": 1234})) as client, asyncio.TaskGroup() as tasks:
            r = tasks.create_task(receive(client)); s = tasks.create_task(send(client))
            r.add_done_callback(lambda _: s.cancel() if len(audio) < COUNT else None)
    except BaseException as e: error = repr(e)
    out.mkdir(exist_ok=True)
    if audio: write_pcm16_wav(out / "reply.wav", b"".join(audio), sample_rate_hz=RATE)
    (out / "events.jsonl").write_text("".join(json.dumps(e, default=str, ensure_ascii=False) + "\n" for e in events))
    summary = {"frames_sent": sent, "frames_received": len(audio), "expected": COUNT, "terminal_event": events[-1]["type"] if events else None, "transcript": "".join(text), "error": error}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False)); print(out.name, summary)
asyncio.run(main())

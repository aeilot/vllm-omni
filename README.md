Haru-4B before/after run: one duplex session, 150 frames (20 s) of real-time audio.

- vLLM-Omni base 0dc6a036345380399b084dc8426204c5010ec591 (`base/`), PR 835ca6fe6044231146787faef99a4720280bc861 (`head/`)
- vLLM 0.36.0, vllm-metal 26633d0f1b5eaae8d77221bd9034cfb0b2a6c1d2 with `vllm-metal.patch`
- Checkpoint higurashi-ai/Haru-4B at 8d6e83bcd3701a76fc27a764965665da1df7da78
- Apple M4, 24 GB, `VLLM_METAL_BACKEND=mps PYTORCH_ENABLE_MPS_FALLBACK=0`

    vllm-omni serve <checkpoint> --served-model-name higurashi-ai/Haru-4B --omni --deploy-config deploy.yaml --host 127.0.0.1 --port 18199
    python client.py out "ws://127.0.0.1:18199/v1/realtime?duplex=1" higurashi-ai/Haru-4B

`question.wav` is synthetic speech (macOS `say`): "Hi Haru. What do you like to talk about?"

Local paths in `server.log` are replaced with placeholders. `events.jsonl` replaces audio payloads with their length; the audio is in `reply.wav`.

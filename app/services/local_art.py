"""Isolated optional SD 1.x worker. Never download model weights."""

import json
import os
from pathlib import Path


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    import torch
    from diffusers import StableDiffusionPipeline

    model = Path(os.environ["KATHA_MODEL"]).expanduser()
    if not model.is_dir():
        raise ValueError("Expected local Diffusers directory")
    pipe = StableDiffusionPipeline.from_pretrained(
        str(model),
        local_files_only=True,
        use_safetensors=True,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
    )
    pipe.enable_attention_slicing()
    if torch.cuda.is_available():
        pipe.enable_model_cpu_offload()
    for i, prompt in enumerate(json.loads(Path("prompts.json").read_text())):
        result = pipe(
            prompt,
            width=640,
            height=384,
            num_inference_steps=24,
            generator=torch.Generator().manual_seed(123),
        )
        result.images[0].save(f"{i}.png")


if __name__ == "__main__":
    main()

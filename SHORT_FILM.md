# Short film export

Install FFmpeg (including ffprobe) for audio checks. On Ubuntu use
`sudo apt install ffmpeg`. From the project root run

```sh
uv sync --frozen
uv run streamlit run app/main.py
```

Choose **Short film** in the sidebar. The Second Pair is ready without an
API key. Alternatively, switch from a story already in the session and
select **Current story**. This splits prose in order without summarizing.
Edit the shared appearance, camera, action and voice for each eight-second
shot. Download before switching views, as edits are temporary.

The ZIP contains UTF-8 character and prompt sheets, the recording script,
SRT captions and a CSV shot list. Captions divide each shot evenly among
its cues. Check sync against the actual performance.

An optional recording (up to 64 MiB) adds timing.txt. The Streamlit server
uses a temporary copy for ffprobe and, for overruns up to ten minutes of
audio, optional FFmpeg silence detection. No generation calls or automatic
audio edits are made. Preview quiet intervals before removing them, as soft
speech may be present. Apply cuts from last to first using original times.

## Verification

Run `uv run pytest -q`. The suite includes an offline Streamlit upload,
a 49-second WAV, on-target and shorter takes, missing ffprobe, malformed
audio, Nepali text and subtitle checks. For a spoken test, five local
FFmpeg Flite readings of the example were padded to 9.8 seconds each.
The upload measured 49.000 seconds. Five suggested 1.800-second cuts
in pauses brought the test copy to 40.000 seconds.

## Local MP4 rendering

Choose **Generate short film** to preview and download a 720p H.264/AAC movie.
FFmpeg needs libass, libx264 and (for English synthesis) Flite. Check with
`ffmpeg -filters | grep -E 'flite|subtitles'`. An uploaded take replaces
Flite. Use a recording for Nepali and install fonts-noto-core for Devanagari.
Long takes must be edited first. Optional NVENC retries on CPU if encoding fails.

Illustrated Himalayas renders a fixed animated storyboard for The Second Pair,
including snowfall, moving prints and a falling bridge. It uses no model.
For custom visuals, install an SD 1.x pipeline in Diffusers directory format
with safetensors weights. Set the path to an existing trusted local model.
The following command installs optional packages and starts the UI:

```bash
export KATHA_MODEL="$HOME/models/sd15"
uv run --with torch --with diffusers --with transformers --with accelerate --with safetensors python -m streamlit run app/main.py
```

Select Local Stable Diffusion. Model loading is offline. Package installation
requires internet on first use. CUDA uses half precision and CPU offloading.
Keep actions concise because the model can truncate prompts. Each shot is a
separate still with a pan, so character details can vary. The score is a
synthesized ambient drone. Captions are timed to the script rather than
transcribed from the recording.

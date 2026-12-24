# Folder to Film

Folder to Film is a lightweight, experimental Python tool that turns numbered keyframes into a short film. An **OpenAI-compatible vision model** groups images into shots and suggests camera movement, timing and sound. Review the plan, then send the shots to ComfyUI. FFmpeg joins the rendered takes into one MP4.

**v0.9.1** supports one fixed workflow, **Pika H3 Flex · Ref2VA · LCM · 6 steps**, at 1280 × 704 and 24 fps. Expect to review cuts and timing, especially for dialogue.

[Download v0.9.1](https://github.com/ai2764/Folder-to-Film/releases/download/v0.9.1/Folder-to-Film-v0.9.1.zip) | [Sample keyframes](examples/Sailboat) | [ComfyUI files](#comfyui-files)

## Try the sample

Extract the ZIP or clone the repository. From the project folder, run the setup script for your system. You need Python 3.10+ with pip and venv. Setup creates a local `.venv` and installs Requests and Pillow. This step needs access to the packages. The sample check itself runs offline, without a GPU or model server.

### Windows Command Prompt

    setup.cmd
    python agent examples/Sailboat --check

### Linux

Install Python 3.10 or later with venv and pip, and FFmpeg with ffprobe. On Ubuntu the packages are python3, python3-venv, python3-pip and ffmpeg.

    sh setup.sh
    python3 agent examples/Sailboat --check

You should see four images and no character or voice references. Use `python3` in place of `python` for the remaining Linux examples.

## Plan and render

Supply your own inference services and model weights. The Python tool is small, but rendering H3 requires suitable hardware.

1. Start an OpenAI-compatible vision server. The connection wizard uses `/models` to list models. The default planning mode needs multimodal chat completions with JSON schema support. See the [LM Studio example](#example-using-lm-studio) or use another compatible server.
2. Install FFmpeg with ffprobe and libx264 on PATH. Set up [ComfyUI and its models](#comfyui-files) separately. The [Comfy-Org reference template](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_pika_h3_flex_ref2va.json) illustrates the node connections. The tool builds each API request internally and ignores the diagram open in the editor.
3. Run `python connect.py`. Enter your API base URL, select the loaded vision model and enter your ComfyUI URL. The wizard checks both services. To plan with just a vision server, copy `settings.example.json` to `settings.local.json`, set `base_url` and `model`, then use `--plan-only`.
4. [Plan the sample film](#make-the-sample-film) and inspect the prompts before rendering. For your own film, replace `examples/Sailboat` with the path to your [numbered images](#your-own-project).

**Privacy** — Planning sends images, filenames and matching character sheets to the vision server. Rendering sends prompts, images and any matching voice clips to ComfyUI. Only use trusted servers and assets you have permission to share.

### One GPU

Use **--unload-lm** with a local LM Studio server only. The script saves every shot plan before unloading the selected instance through LM Studio's native API. It checks the instance list before queuing any H3 shots. A failed unload stops submission. Other loaded models are left alone. Check and plan-only modes never unload anything. Omit the flag for other providers and separate GPUs.

For the next project free cached H3 weights in ComfyUI if necessary and reload your vision model. This script does not evict other sessions or manage unrelated GPU applications. A cold load adds time.

### Optional desktop interface

On Windows double-click **Folder to Film.cmd**. On Linux with Python Tk and a graphical desktop, run **python3 desktop.py**. On Ubuntu the optional Tk package is python3-tk. Enter the API base URL, click **Find models**, select a vision model, enter your ComfyUI URL and click **Check connection**. Choose the keyframes folder, inspect the images and use **Plan only** or **Make film**. Review the confirmation before sending images. The **Unload LM before H3** checkbox enables the same single-GPU behavior for Make film. It starts off. Plan only keeps the model loaded.

## ComfyUI files

Install [H3 Optimizations](https://github.com/Zironic/H3-Optimizations) for H3MemoryOptimization. Use a ComfyUI build with MiniMaxH3ReferenceToVideo and ModelAttentionBackend. Place each file directly in the indicated directory under ComfyUI/models. Keep the exact filenames. Restart ComfyUI after adding files.

- **diffusion_models** · [Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors](https://huggingface.co/WarmBloodAban/Minimax-h3_Singularity/tree/main)
- **loras** · [pika_h3_flex_ref2va_v1_bf16.safetensors](https://huggingface.co/Pika-Labs/Pika-H3-Flex)
- **text_encoders** · [qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/tree/main/text_encoders)
- **vae** · [minimax_h3_video_vae_fp16.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/tree/main/vae)
- **vae** · [minimax_h3_audio_vae_fp32.safetensors](https://huggingface.co/Comfy-Org/MiniMax-H3/tree/main/vae)

The Qwen encoder belongs to H3. The agent uses the vision model ID reported by your inference server. Pika LoRA strength is 1.0. The renderer has no workflow selector, weight overrides or external graph loader. Model files are separate and subject to their respective terms.

## Example using LM Studio

Download [LM Studio](https://lmstudio.ai/download), open it and download a model with image input and structured output. Load it and start the local server from the Developer tab. For the [command line](https://lmstudio.ai/docs/cli/local-models/load), use lms ls to find your installed model key. Replace YOUR_MODEL_KEY with that key. When connecting, select the exact model ID reported by your server.

    lms load YOUR_MODEL_KEY
    lms server start
    lms server status
    python connect.py

Choose the GPU offload and context size that fit your hardware. On a shared card use the unload option when running the agent. [Server commands](https://lmstudio.ai/docs/cli/serve/server-start) use your configured port.

1. Press Enter for http://127.0.0.1:1234/v1 or enter your server's API base.
2. Pick the number beside your loaded model. With current LM Studio on localhost the list filters out text-only models.
3. Enter your ComfyUI address. The usual default is http://127.0.0.1:8188.
4. The wizard checks advertised nodes, weights and FFmpeg. It saves settings.local.json when the checks pass. This checks availability. The sample render tests actual inference.

If you run the tool inside WSL, use server addresses reachable from your Linux shell. The optional LM Studio unload command requires a loopback address.

## Make the sample film

    python agent examples/Sailboat --plan-only
    python agent examples/Sailboat

Run the first command to review the plan. Run the second command when ready to render. The model sees the storyboard and chooses where to cut. It then receives the full images and matching character sheets per shot to plan the camera, action, sound and timing. The bridge validates each result and runs the fixed workflow. Review **storyboard.json** and **directions.json** before rendering. The resulting movie is **Film-704p.mp4** in the output folder.

## Review prompts before rendering

Run the agent with --plan-only to save the shot plan and see the image groups. Open the directory printed after **Saved in**. In the desktop app, **Plan only** opens the same directory in Explorer on Windows and displays the location on Linux.

For example, a shot beginning at frame 06 has its own folder named 06. Read **06/prompt.json** for the exact H3 prompt, including character references, timing and dialogue. **directions.json** summarizes the whole run. **06/plan.json** holds the complete ComfyUI API graph.

The prompt export is for review. Edits to that copy are overwritten on the next run. To revise a shot, adjust the rough idea or dialogue in the keyframe filename, then plan again. When ready, run the same command without --plan-only. The agent reuses the saved plan when its inputs match.

## Your own project

Use the image sequence number followed by an underscore and a rough idea. Each number is unique. Gaps are allowed. Use PNG, JPEG or WebP.

    01_Alex looks outside.png
    02_Alex turns. Push in. Alex asks “Where are you？”.png
    03_The empty station.png

The agent groups one to three consecutive images per take. It inspects up to nine thumbnails per request and carries the last unfinished group into the next window. The bridge checks input order and rejects missing or repeated frames. A shot can use one image alone, opening and closing layouts or a middle layout as well. Keep one spoken line per image and name the speaker. Use curly quotation marks and a full-width question mark for Windows filenames. The filename is a rough idea. Give the sequence number and the story beat. Include the exact words of any dialogue. Add a camera move if it matters. Leave the timing to the agent. Use one English line per shot and a single-word character name followed by says, asks, shouts, yells or whispers. The tool extracts the exact line after Unicode normalization. The agent uses the images, character references and dialogue to estimate seconds within the same call that supplies motion and sound. The script rounds to an H3-compatible frame count at 24 fps. Run **python agent examples/Sailboat --plan-only** to see the timing without starting H3. The file directions.json records estimated_seconds, seconds after rounding and frames. An offline check displays Agent timing until planning runs.

Older files with an explicit duration prefix still use that duration.

## Character references

Create **references** inside your keyframe folder. Use one image per character. A single sheet showing front, side and back views works well. The filename stem is the name used in the shot description.

    Keyframes/
        12_Alex turns to the window. Dolly in.png
        13_Alex waves.png
        references/
            Alex.png
            Alex.wav

Run **python agent Keyframes --check** to see how many images and voices match each shot before sending anything. Use a single name per filename. Matching uses whole words and ignores case. Use PNG, JPEG or WebP for images. Put only the assets you want to use in this folder. One optional WAV per speaker goes to H3 only when that person speaks.

For each shot, the agent sees the selected layouts followed by matching character images. The same images reach H3 in the same order. The numbered keyframes guide composition. The remaining images guide identity. The model can still deviate from the references. Check vision-inputs.json, plan.json and submitted.json in the shot directory to trace inputs. A shot can include up to nine images total, counting keyframes and character sheets.

Existing projects can still use cast.json to map a different filename or add a description. A direct mapping takes priority. Only use authorized assets. The ZIP contains no private characters or voices.

## Connection options and diagnostics

The default schema mode requests structured data. The bridge validates the response and handles workflow execution. Some local backends return the complete constrained object in a separate response field. Only a complete object is accepted there. The CLI also offers --mode tools for native tools or --mode json for JSON text. Match the model ID to the running service. For a different service supporting image_url and /models, supply its versioned API base to the wizard. If /models is missing, copy settings.example.json to settings.local.json and fill in the model ID and endpoints. For authentication set FTF_KEY_ENV to the name of the variable containing the token before running the wizard. Never write tokens into the file. Use HTTPS for remote services.

OPENAI_BASE_URL, OPENAI_MODEL, FTF_KEY_ENV and COMFY_URL override local settings. Clear leftover overrides before connecting. The endpoint receives filenames, image sequences and matching character images. This includes third-party endpoints you configure. The configured ComfyUI server receives images, prompts and matching cast assets. Only connect to trusted endpoints. The agent has no shell or filesystem tool.

    python agent examples/Sailboat --check
    python agent examples/Sailboat --doctor
    python agent examples/Sailboat --plan-only

Check validates folder contents offline. Doctor adds ComfyUI checks. Plan-only calls the language model without submitting a render. If a provider accepts multimodal JSON but lacks native tools, --mode json lets Python dispatch the same fixed graph from validated responses. It does not test native tool calling.

If a listed model file is missing, check its folder, spelling and case. For a missing node, check your ComfyUI startup log. If there are zero cast images, check the exact character spelling in the filenames. For a memory error, load a smaller director or run it separately.

## Results and retries

The output folder sits beside your input at [folder name] - Film / [run ID]. Open Film-704p.mp4. Inspect directions.json, timeline.json and each shot's plan.json, submitted.json, ticket.json, result.json and take.mp4. Treat outputs as private production data. An unchanged run reuses the plan and checked takes. Changing the filenames, source media, model or server can create another run. If a submission is interrupted without a receipt, check ComfyUI history before retrying. Keep the working directory separate from untrusted downloads.

For a coding agent use **from film import make_film** followed by **make_film(folder)**. Run offline tests with **.venv/Scripts/python -m unittest discover -s tests** on Windows or **.venv/bin/python -m unittest discover -s tests** on Linux.

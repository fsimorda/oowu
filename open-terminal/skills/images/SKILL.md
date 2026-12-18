---
name: images
description: Generating pictures with the generate_image tool (ComfyUI, FLUX.2) - writing good image prompts, sizes, using the results in files and PDFs, and what to tell the user when the tool is missing or runs out of GPU memory. Use for any request for a picture, photo, illustration, logo or artwork.
---

# Images

Pictures come from Open WebUI's `generate_image` tool, which runs FLUX.2 in ComfyUI. Never draw a requested picture with Python, SVG or ASCII art. Code is only for charts and diagrams from data (matplotlib, mermaid and similar).

## Write the prompt
- English, plain descriptive sentences, even when the user writes in another language.
- Cover the subject, the setting, the composition (close-up, wide shot, top view), the lighting and the style (photo, watercolour, flat vector, 3D render). Keep the details the user gave, and add only what makes the picture coherent.
- Text that must appear in the image goes in quotes: a sign reading "OPEN". Keep it short.
- Describe what should be there; FLUX does not use negative prompts.
- `size`: `1536x1024` landscape, `1024x1536` portrait, `1024x1024` square. Omit it to use the default.
- One call per picture. For variants, change the prompt rather than repeating it.

## Use the result
- With a terminal selected, the tool result includes `machine_path`: the image is already saved in the working folder. Use that path in Markdown for the `pdf` skill (`![Title](image.png)`), or process it with terminal tools.
- To change an image, pass its absolute path or URL in `image_urls` with a prompt describing the change. This works only when the administrator has set up image editing; if the tool says editing is not available, tell the user.
- After generating, reply in one short sentence. Do not describe the whole picture back.

## When it does not work
- **`generate_image` is not among your tools:** tell the user to switch on **Image** in the **+** menu of the message box (or to tick Image Generation under Default Features in the model's settings), then ask again. Do not fall back to drawing with code.
- **Out of memory, "no free VRAM", or CUDA errors:** the chat model and ComfyUI share one 16 GB GPU, and a big chat model leaves too little. Tell the user to switch to the **Image** model for pictures, which uses a small model and leaves ComfyUI the room. Do not retry in a loop.
- **Any other error:** report the error message once, briefly. Do not retry more than once.

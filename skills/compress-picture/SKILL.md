---
name: compress-picture
description: Compresses and optimises an image for web, SEO, and GEO. Converts to WebP, resizes to 1200px max width, strips EXIF metadata, generates a SEO-friendly filename, updates the blog post MDX coverImage field if one is active, and suggests alt text. Invoke with the image path as args.
---

# Compress Picture

Optimise a source image for web delivery, SEO, and GEO (Generative Engine Optimisation). Takes a source image path as args.

## Steps

### 1. Resolve the source path

Read the image path from args. If not provided, ask the user for it. Confirm the file exists with `ls -lh "SOURCE_PATH"` and note the original file size.

### 2. Generate a SEO-friendly output filename

- If a blog post MDX was recently created or is open, derive the filename from its slug
- Otherwise, derive from the source filename: lowercase, hyphens only, no spaces, no special characters
- Append the brand name if the project has one (e.g. `acme`)
- Always end in `.webp`
- Example: `2027-budget-q4-founders-christmas-acme.webp`
- Output goes in the same directory as the source file

### 3. Run the compression

```bash
npx sharp-cli -i "SOURCE_PATH" -o "OUTPUT_DIR/" -f webp -q 80 resize 1200
```

Note: `-o` takes a directory, not a filename. sharp-cli keeps the original basename with `.webp` extension. Rename after:

```bash
mv "OUTPUT_DIR/ORIGINAL_BASENAME.webp" "OUTPUT_DIR/SEO-FILENAME.webp"
```

- Quality: **80** — right balance for blog photography
- Max width: **1200px** — preserves aspect ratio, sufficient for blog covers at all breakpoints
- Format: **WebP** — best compression-to-quality ratio for web
- EXIF: sharp-cli strips metadata by default (privacy + file size win)

### 4. Report compression results

Run `ls -lh "SOURCE_PATH" "OUTPUT_PATH"` and report:
- Before size
- After size
- % reduction

### 5. Update the blog post MDX

If a blog post MDX file is active or was just created, update its frontmatter `coverImage` field to point to the new WebP file. Use the path relative to `public/`: e.g. `/blog/output-filename.webp`.

### 6. Suggest alt text

Write a descriptive alt text for the image based on:
- What the image shows (derive from the original filename)
- The blog post title or topic
- The project's brand name
- Target: 10–15 words, descriptive, includes the primary keyword

Example: `"Founders reviewing the 2027 Q4 budget together at a Christmas office party, Acme"`

Add it to the MDX frontmatter as `coverImageAlt: "..."` or note it for the author to apply inline.

## SEO checklist
- Filename is descriptive and slug-based ✓
- Format is WebP ✓
- Target file size: under 150KB for blog covers ✓
- Max width 1200px matches blog layout ✓
- Alt text is descriptive and keyword-aware ✓

## GEO checklist (Generative Engine Optimisation)
- Alt text written for LLM indexers, not just screen readers ✓
- Filename matches post slug so crawlers associate image with content ✓
- EXIF stripped — no location/device metadata exposed ✓
- Image caption in body copy (if applicable) reinforces content context ✓

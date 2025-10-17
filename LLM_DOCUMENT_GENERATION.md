# Bentong Ginger LLM Document Generation

This folder contains templates and a minimal script to generate Bentong ginger research documents using an LLM.

## Quickstart (local)

1. Create a prompt file (e.g., `prompts/my_lit_review.txt`) using the templates in `prompts.md`.

2. Export your API key:
   ```bash
   export OPENAI_API_KEY="sk-..."
   # optionally export OPENAI_API_URL if using non-OpenAI endpoint
   ```

3. Run:
   ```bash
   python3 scripts/generate_with_openai.py --title "bentong_lit_review" --prompt-file prompts/my_lit_review.txt
   ```

4. Check `outputs/` for generated files.

## Automation

- A GitHub Action is included (`.github/workflows/generate-docs.yml`) to run on `workflow_dispatch`.
- Set repository secrets: `OPENAI_API_KEY`, `OPENAI_API_URL` (if needed), `LLM_MODEL`.
- Trigger via "Actions" → "Generate Documents" inputting `doc_title` and `prompt_path`.

## Ethics & verification

- Always verify any claim against original literature.
- Do not use model outputs as final protocols without domain expert review.

## Files included

- `prompts.md` - Template prompts for different document types
- `scripts/generate_with_openai.py` - Python script for local generation
- `.github/workflows/generate-docs.yml` - GitHub Actions workflow
- `templates/document_template.md` - Document structure template
- `LLM_DOCUMENT_GENERATION.md` - This README

## Next steps

- If you want RAG: add a small retriever using FAISS or whoosh pointing to your PDF corpus
- If you want a stricter verification step, add a second script that parses the model's "sources" JSON and checks that each URL/DOI resolves
- Build a Jupyter notebook pipeline for iterative human-in-the-loop review

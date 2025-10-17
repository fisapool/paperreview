# LLM Prompt Templates & Guidance for Bentong Ginger Research

## Purpose
- Reusable, specific prompts to generate literature reviews, abstracts, methods, experimental protocols, grant text, and summaries related to Bentong ginger (Zingiber officinale Roscoe, Bentong cultivar).
- Guidance to reduce hallucinations and evaluate outputs.

## General rules for prompts
- Always include: objective, audience, required sections, length limits, and any primary sources or datasets to cite.
- Ask the model to output a JSON "sources" list with exact citations/URLs when possible.
- Request uncertainty flags: when the model is unsure, it should mark sentences with "[uncertain]".

## 1) Literature Review (short)
**Prompt:**
"You are an expert plant physiologist writing a concise literature review (800–1200 words) on Bentong ginger research focusing on: agronomy, phytochemistry, and post-harvest handling. Target audience: postgraduate researchers. Include: summary paragraphs under headings (Agronomy, Phytochemistry, Post-harvest), 8–12 up-to-date references (APA style) with DOIs or URLs where available, and a 3-bullet 'Gaps & Next Steps' section. Produce a JSON array called sources listing full citations and URLs. If uncertain about a fact, annotate with [uncertain]."

## 2) Experimental Protocol / Methods (field trial)
**Prompt:**
"You are a senior agronomist. Produce a field trial protocol to compare fertilizer regimes for Bentong ginger. Include: objective, experimental design (randomized complete block design), sample size, plot size, treatments, sowing/transplanting dates, soil prep, irrigation schedule, measurement schedule (growth, yield, rhizome quality), sample processing, statistical analysis plan (R code outline), and safety/QA notes. Output should be a reproducible protocol and a 'materials and equipment' checklist."

## 3) Abstract (for a 3000-word paper)
**Prompt:**
"Write a structured 250-word abstract for a research paper titled '{TITLE}'. Include background, objective, methods (concise), key results (with numbers where possible — if unavailable mark as [data needed]), conclusion, and 3 keywords."

## 4) Grant/Project Summary (1 page)
**Prompt:**
"Write a one-page project summary to obtain funding for Bentong ginger post-harvest loss reduction. Include: problem statement (local/regional relevance), hypothesis, aims (3 aims), methodology (field + lab), timeline (12–18 months), outcomes & impact, and budget summary (high-level). Target audience: agricultural funding body."

## 5) Poster / Outreach Summary (for farmers)
**Prompt:**
"Create a one-page extension brochure (max 400 words) explaining best practices for Bentong ginger cultivation and storage. Use simple language, actionable bullets, and include a short 'do's and don'ts' checklist."

## Evaluation & QA checklist
- **Accuracy**: Are factual claims supported by citations? (Yes/No)
- **Verifiability**: Do the sources exist and match claims? (Yes/No)
- **Specificity**: Does the text provide numbers/tight parameters vs. vague language?
- **Reproducibility**: Are methods detailed enough to repeat?
- **Safety & Ethics**: Are biosafety or ethical considerations addressed?
- **Hallucination flags present?** (Yes/No)

## Hallucination mitigation tips
- Supply the LLM curated seed documents (papers, lab notes) in the prompt or as context.
- Ask the model to output a "sources" JSON array with URLs and DOIs.
- Use verification step: ask the model to mark statements it derived from the provided sources vs. external inference.
- If possible, use retrieval-augmented generation (RAG) so the model has access to your repo or a set of PDFs.
- Always verify critical facts (chemical names, concentrations, regulatory claims) against original literature.

## Example short abstract (generated)
"Background: Bentong ginger (Zingiber officinale Bentong cultivar) is valued for its high pungency and medicinal properties but limited post-harvest handling data hinders marketability. Objective: To evaluate the effect of storage temperature and humidity on rhizome quality over 12 weeks. Methods: Rhizomes were stored at 4°C, 15°C, and 25°C with 60% and 90% relative humidity; quality metrics included weight loss (%), firmness (N), and total phenolic content (mg GAE/g). Results: Storage at 15°C, 60% RH minimized weight loss (4.2% ± 0.6) and retained phenolics (1.8 ± 0.2 mg GAE/g) compared with 25°C/90% RH (weight loss 12.5% ± 1.1). Conclusion: Moderate cool storage preserves Bentong ginger quality; processors should avoid high humidity warm storage. [data needed — confirm values with experiments]"

## Next steps
- Decide whether to automate generation (script + GitHub Action) or run ad hoc.
- Provide any local data, seed papers, or preferred citation sources to anchor outputs.

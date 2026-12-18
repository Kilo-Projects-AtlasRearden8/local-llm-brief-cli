Problem: Dylan Asdale (RN turned AI author, founder of Asdale Dynamics, LLC) writes beginner-friendly AI manuals and books. His readers and he himself need to summarize long documents (e.g., a 60-page KDP manuscript, a stack of hospital paperwork, long AI research notes) into short Markdown briefs they can keep and publish. Today they paste that text into public chatbots, which is risky: unpublished manuscripts and patient-identifiable paperwork leave the machine, it costs money per use, requires internet, and produces no local Markdown file they control.

Who: beginner AI readers, self-published authors, healthcare workers, and small-business owners in Asdale Dynamics' audience who want private, local-first, step-by-step AI tools.

Today: they copy document text into public chatbots (ChatGPT/Claude) and copy the output back by hand. It hurts because sensitive text goes to a third-party cloud, there is no local Markdown output, it needs internet and an account, and long documents get truncated or lose structure.

Alternatives: (1) Obsidian with local-LLM plugins — powerful but heavy to configure and not beginner-friendly; (2) public chatbots — simple but cloud-dependent, privacy-risky, and no local Markdown artifact. Neither is a tiny, tested, offline-capable CLI with length control.

Why this wins: a small Python CLI that chunks long documents, summarizes each chunk through a configurable OpenAI-compatible endpoint (default Ollama, fully local, no API keys), merges results, honors a target length, and writes a local Markdown file. Tested offline with a mock endpoint, MIT licensed, beginner-friendly docs, credited to Asdale Dynamics, LLC.

VERDICT: BUILD

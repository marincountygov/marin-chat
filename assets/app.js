// Marin Spec behavior: what Copy prompt copies. The shell owns the Copy button, the steps (`nav[data-steps]`: one step
// at a time, the state words, the progress line, "On this page", Previous and Next), routing, menus, and the shared copy helper.
// Prompt text lives in prompts/*.md and is copied into index.html by scripts/sync-prompts.py; this file never
// holds prompt text or project content.

document.addEventListener('DOMContentLoaded', () => {
  // Copy prompt is the shell's action button (<marin-actions>): it copies the prompt as plain text and says what
  // happened. Without JavaScript there is no button; the prompt text is always on the page to select by hand.
  document.querySelectorAll('.spec-prompt marin-actions[for]').forEach((group) => {
    const source = document.querySelector(group.getAttribute('for'));
    window.marinActions(group, { formats: { prompt: { label: 'text', as: 'text', make: () => source.textContent } } });
  });
});

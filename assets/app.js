// Marin Chat behavior: what a Copy button copies. The shell owns the button, the steps (`nav[data-steps]`: one step
// at a time, the state words, the progress line, "On this page", Previous and Next), routing, menus, and the shared copy helper.
// Prompt text comes from marin-skills through scripts/sync-guides.py; this file never holds prompt text.

document.addEventListener('DOMContentLoaded', () => {
  // Copy is the shell's action button (<marin-actions>): it copies the prompt as plain text and says what happened.
  // Without JavaScript there is no button; the prompt text is always on the page to select by hand.
  document.querySelectorAll('.chat-prompt marin-actions[for]').forEach((group) => {
    const source = document.querySelector(group.getAttribute('for'));
    window.marinActions(group, { formats: { prompt: { label: 'text', as: 'text', make: () => source.textContent } } });
  });
});

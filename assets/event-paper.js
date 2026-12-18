// Keep each printable section readable even when scripting is disabled.
for (const sheet of document.querySelectorAll('.event-paper, .event-plan')) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'event-print';
  button.textContent = (sheet.getAttribute('aria-label') || sheet.querySelector('summary').textContent) + 'を印刷';
  button.addEventListener('click', () => {
    sheet.classList.add('printing');
    window.print();
  });
  if (sheet.matches('details')) sheet.append(button);
  else sheet.after(button);
}
window.addEventListener('afterprint', () => {
  document.querySelector('.printing')?.classList.remove('printing');
});

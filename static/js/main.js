// Small client-side enhancement: make file inputs show the selected filename.
document.querySelectorAll('input[type="file"]').forEach((input) => {
  input.addEventListener('change', () => {
    if (input.files.length) input.title = input.files[0].name;
  });
});

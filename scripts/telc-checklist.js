const checklist = document.querySelector('[data-telc-checklist]');
if (checklist) {
  const boxes = [...checklist.querySelectorAll('input[type="checkbox"]')];
  const count = checklist.querySelector('.telc-checklist__count');
  const progress = checklist.querySelector('progress');
  const update = () => {
    const done = boxes.filter((box) => box.checked).length;
    count.textContent = `${done}/${boxes.length}`;
    progress.value = done;
  };
  checklist.addEventListener('change', update);
  checklist.querySelector('button').addEventListener('click', () => {
    boxes.forEach((box) => { box.checked = false; });
    update();
  });
}

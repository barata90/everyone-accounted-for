const top = document.querySelector('.top');
const button = top.querySelector('.menu');
button.addEventListener('click', () => button.setAttribute('aria-expanded', String(top.classList.toggle('open'))));

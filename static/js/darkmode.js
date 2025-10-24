document.addEventListener('DOMContentLoaded', ()=>{
  const btn = document.querySelector('.dark-toggle');
  if(!btn) return;
  btn.addEventListener('click', ()=>{
    document.body.classList.toggle('dark');
    localStorage.setItem('theme', document.body.classList.contains('dark') ? 'dark' : 'light');
  });
  if(localStorage.getItem('theme')==='dark') document.body.classList.add('dark');
});

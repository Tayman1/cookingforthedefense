// Plays how to say a brand name. One recording at a time; nothing plays by itself.
(() => {
  const player = new Audio();
  let on = null;
  const off = () => { if (on) on.classList.remove("on"); on = null; };
  player.addEventListener("ended", off);
  player.addEventListener("error", off);
  for (const b of document.querySelectorAll(".say")) {
    b.hidden = false;
    b.addEventListener("click", () => {
      off();
      on = b;
      b.classList.add("on");
      player.src = b.dataset.say;
      player.play().catch(() => { if (on === b) off(); });
    });
  }
})();

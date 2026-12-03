// The home page demo: one tap adds a hot flash at the current hour. Nothing is stored or sent.
const flash = document.getElementById("flash"), count = document.getElementById("count"),
  say = document.getElementById("say"), bars = document.getElementById("bars");
let taps = 0;
flash.addEventListener("click", () => {
  const now = new Date(), bar = bars.children[now.getHours()];
  taps += 1;
  count.textContent = taps;
  bar.style.setProperty("--n", Math.min(11, +bar.style.getPropertyValue("--n") + 1));
  bar.classList.add("hit");
  const time = now.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
  say.innerHTML = "<strong>Logged at " + time + ". That is the whole entry.</strong> In Tansy, how strong it felt can be added later, or left out.";
});

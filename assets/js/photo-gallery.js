// Opens the photos on /photos/ in a full-window viewer. The page supplies each photo's thumbnail,
// large version (`data-large`) and original (`href`).

const links = [...document.querySelectorAll(".photo-gallery-item")];
const modal = document.getElementById("photoModal");
const modalImage = document.getElementById("modalImage");
const originalLink = document.getElementById("originalLink");

// Loads the large version off screen. Reusing one image cancels the previous download when the
// viewer moves to another photo or closes.
const loader = new Image();
let current = 0;

async function show(index, direction = 1) {
  current = (index + links.length) % links.length;
  const link = links[current];
  const thumbnail = link.querySelector("img");

  // The thumbnail fills the photo's final space until the large version is ready.
  const ratio = thumbnail.getAttribute("width") / thumbnail.getAttribute("height");
  modalImage.style.setProperty("--ratio", ratio);
  modalImage.src = thumbnail.src;
  modalImage.alt = thumbnail.alt;
  originalLink.href = link.href;
  modal.classList.add("loading");
  if (!modal.open) modal.showModal();

  loader.src = link.dataset.large;
  let failed = false;
  try {
    await loader.decode();
  } catch {
    failed = true;
  }
  // By now the viewer may have closed or moved to another photo.
  if (!modal.open || links[current] !== link) return;
  modal.classList.remove("loading");
  if (failed) return;
  modalImage.src = link.dataset.large;

  const next = links[(current + direction + links.length) % links.length];
  new Image().src = next.dataset.large;
}

const step = (direction) => show(current + direction, direction);

links.forEach((link, index) =>
  link.addEventListener("click", (event) => {
    // Leave "open in a new tab" and similar shortcuts to the browser.
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show(index);
  }),
);

document.getElementById("prevButton").addEventListener("click", () => step(-1));
document.getElementById("nextButton").addEventListener("click", () => step(1));
document.getElementById("closeButton").addEventListener("click", () => modal.close());
modal.addEventListener("click", (event) => {
  if (event.target === modal) modal.close();
});
modal.addEventListener("keydown", (event) => {
  if (event.key === "ArrowLeft") step(-1);
  if (event.key === "ArrowRight") step(1);
});
// Escape also closes the dialog.
modal.addEventListener("close", () => loader.removeAttribute("src"));

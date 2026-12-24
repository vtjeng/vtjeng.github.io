// Opens the photos on /photos/ in a full-window viewer. The page supplies each photo's thumbnail,
// large version (`data-large`) and original (`href`).

const links = [...document.querySelectorAll(".photo-gallery-item")];
const modal = document.getElementById("photoModal");
const originalLink = document.getElementById("originalLink");

let current = 0;
// Loads the current photo's large version off screen.
let loader = new Image();
let modalImage = document.getElementById("modalImage");

const linkAt = (index) => links[(index + links.length) % links.length];

async function show(index, direction = 1) {
  current = (index + links.length) % links.length;
  const link = links[current];
  const thumbnail = link.querySelector("img");

  // The thumbnail fills the photo's final space until the large version is ready. Each photo gets a
  // new element, because an <img> whose `src` changes keeps showing the old picture, stretched to the
  // new proportions, until the new one loads.
  const image = new Image();
  image.id = "modalImage";
  image.alt = thumbnail.alt;
  image.decoding = "sync";
  const ratio = thumbnail.getAttribute("width") / thumbnail.getAttribute("height");
  image.style.setProperty("--ratio", ratio);
  image.src = thumbnail.src;
  modalImage.replaceWith(image);
  modalImage = image;
  originalLink.href = link.href;
  modal.classList.add("loading");
  if (!modal.open) modal.showModal();

  // The gallery loads thumbnails lazily, so the neighbours' may be missing.
  for (const step of [-1, 1]) linkAt(current + step).querySelector("img").loading = "eager";

  // Each photo gets its own loader. If they shared one, cancelling an old download could also fail the
  // new one, which would leave the thumbnail on screen.
  loader.removeAttribute("src");
  const large = new Image();
  loader = large;
  large.src = link.dataset.large;
  let failed = false;
  try {
    await large.decode();
  } catch {
    failed = true;
  }
  // By now the viewer may have closed or moved to another photo.
  if (!modal.open || loader !== large) return;
  modal.classList.remove("loading");
  if (failed) return;
  modalImage.src = link.dataset.large;

  new Image().src = linkAt(current + direction).dataset.large;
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
// On the document, so that the arrow keys work wherever a click has left the focus.
document.addEventListener("keydown", (event) => {
  if (!modal.open) return;
  if (event.key === "ArrowLeft") step(-1);
  if (event.key === "ArrowRight") step(1);
});
// Escape also closes the dialog. This event arrives late enough for the viewer to have reopened.
modal.addEventListener("close", () => {
  if (!modal.open) loader.removeAttribute("src");
});

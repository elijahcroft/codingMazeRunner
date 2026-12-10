// ✨ Extras: 🔧 toy code, 🏗️ Show it off, ⛳ Fewer lines, 🎬 Free stage and 🧪 Try a line stay out of
// sight until the teacher's ✨ Extras switch is on, or this student has used them before
// (S.extras, from pixel_extras.py). The Free stage also shows once every mission is done.
function extraOn(name) {
  return !S || !S.extras || S.extras[name] !== false;
}
function extrasPaint() {
  document.body.classList.toggle("no-extra-try", !extraOn("try"));
}

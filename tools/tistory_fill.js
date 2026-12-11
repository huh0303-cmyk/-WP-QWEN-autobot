// On https://<blog>.tistory.com/manage/newpost/ (new, empty editor): fill one prepared post
// (title, body, uploaded 1:1 photo, category, tags) and press 임시저장. Never publishes.
// Set window.__base (raw URL of the repo at a commit, with trailing slash) and window.__file first.
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const need = s => { const e = document.querySelector(s); if (!e) throw new Error('not found: ' + s); return e; };
  const set = (el, v) => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  };
  try {
    const post = await (await fetch(`${window.__base}data/tistory-week/${window.__file}`)).json();
    if (post.blog !== location.hostname.split('.')[0]) throw new Error('wrong blog for ' + window.__file);
    if (need('#post-title-inp').value.trim()) throw new Error('editor is not empty');
    const drafts = async () => (await (await fetch('/manage/drafts', { cache: 'no-store' })).json()).data || [];
    if ((await drafts()).some(d => d.title === post.title)) return 'already saved ' + window.__file;
    const url = post.image.startsWith('http')
      ? post.image + '?auto=compress&cs=tinysrgb&w=1000&h=1000&fit=crop' : window.__base + post.image;
    const blob = await (await fetch(url)).blob();
    const ed = window.tinymce.get('editor-tistory');
    set(need('#post-title-inp'), post.title);
    ed.setContent(post.body);
    ed.selection.setCursorLocation(ed.getBody(), 0);

    const inputs = [];
    const click = HTMLInputElement.prototype.click;
    HTMLInputElement.prototype.click = function () { if (this.type === 'file') { inputs.push(this); return; } return click.call(this); };
    need('#mceu_0 button, #mceu_0').click();
    await sleep(800);
    [...document.querySelectorAll('.mce-menu-item, [role=menuitem]')].find(e => e.textContent.trim().startsWith('사진')).click();
    await sleep(600);
    HTMLInputElement.prototype.click = click;
    if (!inputs.length) throw new Error('image input not captured');
    const dt = new DataTransfer();
    dt.items.add(new File([blob], window.__file.replace('.json', '.jpg'), { type: 'image/jpeg' }));
    inputs[0].files = dt.files;
    inputs[0].dispatchEvent(new Event('change', { bubbles: true }));
    const body = ed.getBody();
    // getContent() throws while Tistory is still uploading the photo.
    const uploaded = () => {
      try {
        const i = body.querySelector('img');
        return !!i && !/^(blob|data):/.test(i.src) && ed.getContent().includes('##_Image');
      } catch (e) { return false; }
    };
    for (let i = 0; i < 40 && !uploaded(); i++) await sleep(500);
    await sleep(2000);
    const img = body.querySelector('img');
    if (!img) throw new Error('image upload failed');
    let figure = img;
    while (figure.parentElement !== body && figure.parentElement !== body.firstElementChild) figure = figure.parentElement;
    if (figure.parentElement !== body) body.insertBefore(figure, body.firstElementChild);
    img.alt = post.image_alt;
    ed.undoManager.add();
    ed.save();

    need('#category-btn').click();
    await sleep(500);
    const option = [...document.querySelectorAll('#category-list *')]
      .find(e => !e.children.length && e.textContent.replace(/^[-\s]+/, '').trim() === post.cat);
    if (!option) throw new Error('category missing: ' + post.cat);
    option.click();
    await sleep(300);
    const tag = need('#tagText');
    for (const t of post.tags.split(',').filter(Boolean)) {
      set(tag, t);
      for (const type of ['keydown', 'keypress', 'keyup'])
        tag.dispatchEvent(new KeyboardEvent(type, { key: 'Enter', keyCode: 13, which: 13, bubbles: true }));
      await sleep(120);
    }
    const save = [...document.querySelectorAll('a, button')].find(e => e.textContent.trim() === '임시저장');
    if (!save) throw new Error('temp save button missing');
    save.click();
    await sleep(3500);
    const list = await drafts();
    if (!list.some(d => d.title === post.title)) throw new Error('draft not found after save');
    return `saved ${window.__file} | ${document.querySelector('#category-btn').textContent.trim()} | drafts ${list.length}`;
  } catch (error) {
    return 'stopped: ' + error.message;
  }
})();

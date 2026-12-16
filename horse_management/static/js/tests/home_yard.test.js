// Run with: node --test 'static/js/tests/*.test.js'   (from horse_management/)
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { MEDIA, wants3d } = require('../home_yard.js');

// A window with a screen that matches MEDIA or not, WebGL or not, and a request to save data or not.
function win({ big = true, webgl = true, saveData } = {}) {
    return {
        matchMedia: (query) => ({ matches: query === MEDIA && big }),
        WebGL2RenderingContext: webgl ? function () {} : undefined,
        navigator: saveData === undefined ? {} : { connection: { saveData } },
    };
}

test('wants3d: a big screen with WebGL gets the 3D yard', () => {
    assert.equal(wants3d(win()), true);
    assert.equal(wants3d(win({ saveData: false })), true);
});

test('wants3d: a phone, a small window, no WebGL or a request to save data keep the picture of the app', () => {
    assert.equal(wants3d(win({ big: false })), false);
    assert.equal(wants3d(win({ webgl: false })), false);
    assert.equal(wants3d(win({ saveData: true })), false);
    assert.equal(wants3d({ navigator: {} }), false);
});

test('the script in the head of Home makes the same test as wants3d', () => {
    const html = fs.readFileSync(path.join(__dirname, '../../../templates/marketing/home.html'), 'utf8');
    const head = html.slice(html.indexOf('{% block page_styles %}'), html.indexOf('{% endblock %}'));
    assert.ok(head.includes(`m('${MEDIA}')`), 'the media query');
    assert.ok(head.includes('w.WebGL2RenderingContext'), 'WebGL');
    assert.ok(head.includes('c.saveData'), 'save data');
    assert.ok(head.includes("classList.add('yard-3d')"), 'the class on <html>');
});

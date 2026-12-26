# Pretend phone for version 3 (runs in Python 2.2 without pictures, or 2.7 with Pillow). argv: script seconds [scenario...]
# down:HOST[:PORT]:FROM-TO = silent, stop:HOST:PORT:FROM-TO = refused at once, all:FROM-TO, smsfail:N, silentsms, sms:TIME:NUMBER:WORDS
# menu:TIME:NAME, key:TIME:up|down|select|right, ans:a|b|c (answers for dialogs), list:FILE, web:FILE (what a page returns), shot:TIME:FILE, hour:H, set:TEXT, size:WxH
import os, sys, types, time
try: from PIL import Image as PI, ImageDraw, ImageFont
except ImportError: PI = None
script, life = sys.argv[1], float(sys.argv[2])
rt = time.time; T0 = rt(); timers = []; seq = [0]; texts = []; downs = []; stops = []; notes = []; beeps = []; answers = []; fails = [0]
st = {'joins': 0, 'live': 0, 'peak': 0, 'conns': 0, 'lights': 0}; cb_in = [None]; box = {}; web = ['']; paths = []; hour = [12]; size = [(240, 320)]; keys = {}; reads = []; WD = '/tmp/n95/'
def now(): return rt() - T0
def at(s, f):
    seq[0] = seq[0] + 1; e = [rt() + s, seq[0], f]; timers.append(e); timers.sort(); return e
def turn(end=0):
    if end or now() > life:
        for x in texts: print 'TEXT %.1f %s %s' % x
        for n in notes: print 'NOTE', repr(n)
        print 'STATE', st, 'BEEPS', beeps, 'LEFT', answers
        for p in paths[-1:]: print 'PATH', p
        for f in ('log', 'list', 'set', 'owner'):
            try: print 'FILE', f, repr(open(WD + 'n95watch_%s.txt' % f).read()[-3000:])
            except IOError: pass
        sys.stdout.flush(); os._exit(0)
    if timers and timers[0][0] <= rt():
        f = timers.pop(0)[2]
        if f: f()
    else: time.sleep(0.004)
class Lock:
    on = 0
    def signal(s): s.on = 1
    def wait(s):
        while not s.on: turn()
        s.on = 0
class Timer:
    e = None
    def after(s, t, f): s.e = at(t, f)
    def cancel(s):
        if s.e: s.e[2] = None
def hit(l, host, port):
    for h, p, a, b in l:
        if h in (host, '*') and p in (port, 0) and a <= now() < b: return 1
class S:
    def __init__(s, *a): st['live'] = st['live'] + 1; st['conns'] = st['conns'] + 1; st['peak'] = max(st['peak'], st['live']); s.shut = 0
    def later(s, d, f):
        def g():
            if not s.shut: f()
        at(d, g)
    def connect(s, a, cb):
        assert type(a[0]) == type('') and type(a[1]) == type(1), a
        s.a = a
        if hit(downs, a[0], a[1]): return
        if hit(stops, a[0], a[1]): s.later(0.002, lambda: cb(('socket error', 'refused'))); return
        s.later(0.002, lambda: cb((0, 'ok')))
    def send(s, d, f, cb):
        paths.append(d.split(' ')[1]); body = web[0]
        if paths[-1][:3] == '/b?': body = 'OK\nAll servers OK\nEND\n'
        s.d = 'HTTP/1.0 200 OK\r\nServer: x\r\n\r\n' + body
        if paths[-1][-6:] == 'nofile': s.d = 'HTTP/1.0 404 Not Found\r\nContent-Length: 2\r\n\r\nno'
        s.later(0.002, lambda: cb(len(d)))
    def recv(s, n, f, cb):
        x, s.d = s.d[:200], s.d[200:]; s.later(0.001, lambda: cb(x))
    def close(s): s.shut = 1; st['live'] = st['live'] - 1
class AP:
    def start(s): st['joins'] = st['joins'] + 1
    def stop(s): pass
    def ip(s): return u'192.168.7.20'
def mod(n, **k):
    m = types.ModuleType(n); m.__dict__.update(k); sys.modules[n] = m; return m
class Msg:
    def __init__(s, number, text, name, enc, cb):
        assert type(text) is types.UnicodeType and len(text) <= 160, len(text)
        text.encode('ascii')
        at(0.002, lambda: cb(0))
        if 'silentsms' in sys.argv: return
        if fails[0]: fails[0] = fails[0] - 1; at(0.01, lambda: cb(11)); return
        def ok(): texts.append((now(), number, text)); cb(3)
        at(0.01, ok); at(0.02, lambda: cb(4))
class Inbox:
    def bind(s, f): cb_in[0] = f
    def address(s, i): return box[i][0]
    def content(s, i): return box[i][1]
def u(x): assert type(x) is types.UnicodeType, repr(x); return x
def rgb(c): return (c >> 16, c >> 8 & 255, c & 255)
FD = '/f/'; fonts = {}
def ft(f):
    k = (int(round(f[1] / 1.17)), f[2] & 1)
    if not fonts.has_key(k): fonts[k] = ImageFont.truetype(FD + ('book.ttf', 'bold.ttf')[k[1]], k[0])
    return fonts[k]
class Img:
    def __init__(s, size, i=None):
        s.size = size; s.i = i
        if PI and not i: s.i = PI.new('RGB', size)
        if PI: s.d = ImageDraw.Draw(s.i)
    def new(size, mode='RGB16'): return Img(size)
    new = staticmethod(new)
    def open(name):
        name = u(name).replace(u'\\', u'/').replace(u'c:/data/n95watch/', unicode(os.path.dirname(script)) + u'/extras/data/n95watch/')
        f = open(name.encode('ascii'), 'rb'); assert f.read(4) == '\x89PNG'; f.close()
        if PI:
            i = PI.open(name).convert('RGB'); return Img(i.size, i)
        return Img((240, 320))
    open = staticmethod(open)
    def clear(s, c=0xffffff):
        if PI: s.d.rectangle((0, 0) + s.size, rgb(c))
    def blit(s, o, target=(0, 0), source=None, mask=None, scale=0):
        if PI:
            i = o.i
            if source: i = i.crop(tuple(source[0]) + tuple(source[1]))
            s.i.paste(i, tuple(target))
    def rectangle(s, r, outline=None, fill=None):
        assert r[0] <= r[2] and r[1] <= r[3], r
        if PI: s.d.rectangle((r[0], r[1], r[2] - 1, r[3] - 1), rgb(fill))
    def line(s, r, outline=None):
        if PI: s.d.line(r, rgb(outline))
    def text(s, p, t, fill=0, font=None):
        u(t); assert type(p[0]) == type(1), p
        words.append(t)
        if PI: f = ft(font); s.d.text((p[0], p[1] - f.getmetrics()[0]), t, rgb(fill), f)
    def measure_text(s, t, font=None, maxwidth=-1, maxadvance=-1):
        w = int(len(t) * font[1] * 0.45)
        if PI: w = ft(font).getsize(t)[0]
        return ((0, 0, w, font[1]), w, len(t))
words = []
class Canvas:
    def __init__(s, redraw_callback=None, event_callback=None, resize_callback=None): s.r = redraw_callback; s.size = size[0]; at(0.01, lambda: s.r((0, 0, 240, 320)))
    def bind(s, k, f): keys[k] = f
    def blit(s, i, target=(0, 0), source=None, mask=None, scale=0): last[0] = i
last = [None]
app = types.ModuleType('app'); app.set_exit = lambda: None
def sleep(t): l = Lock(); at(t / 50.0, l.signal); l.wait()
def ask(kind, q, *rest):
    u(q); d = None
    if rest: d = rest[0]
    if kind == 'text' and d is not None: u(d)
    notes.append((kind, q, d))
    if not answers: a = {'query': '1', 'text': '-', 'number': '-'}[kind]
    else: a = answers.pop(0)
    if a == '-': return None
    if a == '=': return d
    if kind == 'text': return unicode(a, 'utf-8')
    if a == '': return None
    return int(a)
def pick(l, q=u''):
    for x in l: u(x)
    notes.append(('pick', q, len(l))); a = answers.pop(0)
    if a == '-': return None
    return int(a)
class Player:
    def bind(s, f): s.f = f
    def open_file(s, n):
        s.n = u(n); at(0.001, lambda: s.f(0, 1, 0))
    def play(s, a, b): beeps.append(str(s.n[-8:-4]))
class Sound:
    def __init__(s): s._player = Player()
    def state(s): return 1
    def max_volume(s): return 10
    def set_volume(s, v): assert v == 3
def light(): st['lights'] = st['lights'] + 1
mod('e32', Ao_lock=Lock, Ao_timer=Timer, ao_sleep=sleep, reset_inactivity=light)
mod('graphics', Image=Img, FONT_BOLD=1, FONT_ANTIALIAS=16)
mod('audio', Sound=Sound, EOpen=1)
mod('appuifw', app=app, Canvas=Canvas, query=lambda q, k, *d: ask(k, q, *d), note=lambda t, k='info': notes.append((k, u(t))), selection_list=lambda l, s=0: pick(l), popup_menu=pick)
mod('sysinfo', battery=lambda: 71, signal=lambda: 7, free_ram=lambda: 16 * 1048576, active_profile=lambda: 'general')
mod('_messaging', ESent=3, EDeleted=4, EScheduleFailed=10, ESendFailed=11, ENoServiceCentre=12, EFatalServerError=13, EEncoding7bit=1, Messaging=Msg)
mod('inbox', Inbox=Inbox)
mod('socket', AF_INET=2, SOCK_STREAM=1, socket=S, select_access_point=lambda: 3, access_point=lambda i: AP(), set_default_access_point=lambda a: None)
if not os.path.isdir(WD): os.makedirs(WD)
def put(f, t): f = open(WD + f, 'wb'); f.write(t); f.close()
def arrive(who, w): i = len(box) + 1; box[i] = (unicode(who), unicode(w)); cb_in[0](i)
def press(name):
    for n, f in app.menu:
        if type(f) is types.TupleType:
            for a, b in f:
                if a == name: b(); return
        elif n == name: f(); return
    raise KeyError(name)
def key(k):
    if k == 'right': app.exit_key_handler()
    else: keys[{'up': 63497, 'down': 63498, 'select': 63557}[k]]()
def shot(f): last[0].i.resize((480, 640), PI.LANCZOS).save(f)
def span(x): return map(float, x.split('-'))
for a in sys.argv[3:]:
    p = a.split(':')
    if p[0] == 'down':
        if len(p) == 3: p.insert(2, '0')
        downs.append((p[1], int(p[2])) + tuple(span(p[3])))
    elif p[0] == 'stop': stops.append((p[1], int(p[2])) + tuple(span(p[3])))
    elif p[0] == 'all': downs.append(('*', 0) + tuple(span(p[1])))
    elif p[0] == 'smsfail': fails[0] = int(p[1])
    elif p[0] == 'sms': at(float(p[1]), lambda p=p: arrive(p[2], p[3]))
    elif p[0] == 'menu': at(float(p[1]), lambda p=p: press(unicode(p[2])))
    elif p[0] == 'key': at(float(p[1]), lambda p=p: key(p[2]))
    elif p[0] == 'ans': answers.extend(a[4:].split('|'))
    elif p[0] == 'list': put('n95watch_list.txt', open(p[1], 'rb').read())
    elif p[0] == 'card': put('n95watch(01).txt', open(p[1], 'rb').read())
    elif p[0] == 'web': web[0] = open(p[1], 'rb').read()
    elif p[0] == 'owner': put('n95watch_owner.txt', p[1]); put('n95watch_ap.txt', '3')
    elif p[0] == 'set': put('n95watch_set.txt', p[1].replace(',', '\n'))
    elif p[0] == 'hour': hour[0] = int(p[1])
    elif p[0] == 'size': size[0] = tuple(map(int, p[1].split('x')))
    elif p[0] == 'shot' and PI: at(float(p[1]), lambda p=p: shot(p[2]))
def ltime(*a):
    x = list(time.localtime(*a))
    if not a: x[3] = hour[0]
    return tuple(x)
clk = mod('clk', time=rt, strftime=time.strftime, localtime=ltime)
src = open(script).read()
for a, b in (('EVERY = 300', 'EVERY = 0.6'), ('RETRY = 60 ', 'RETRY = 0.3 '), ('GIVE_UP = 10', 'GIVE_UP = 0.05'), ('SLOW = 2.5', 'SLOW = 0.04'), ('SMS_WAIT = 90', 'SMS_WAIT = 0.3'),
             ('max(1, seconds)', 'max(0.01, seconds)'), ('int(time.time() - began)', '(time.time() - began)'), ('wait - took - 1', 'wait - took - 0.02'), ("'c:\\\\data\\\\'", "'" + WD + "'"),
             ('import time\n', 'import clk\ntime = clk\n'), ("__name__ == '__main__'", "1")):
    assert src.find(a) >= 0, a
    src = src.replace(a, b)
exec compile(src, script, 'exec') in {'__name__': 'x'}
turn(1)

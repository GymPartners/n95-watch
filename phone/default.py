# N95 Watch 3: a home server alarm for old Nokia S60 phones.
# Checks your services over Wi-Fi and texts you from the phone's own SIM.
# Python for S60 1.4.5 = Python 2.2: old syntax only.
import appuifw
import e32
import graphics
import inbox
import _messaging
import os
import socket
import sysinfo
import time

VERSION = '3'
EVERY = 300        # seconds between checks
RETRY = 60         # seconds to wait when something has just changed
GIVE_UP = 10       # seconds before one connection counts as failed
SLOW = 2.5         # a failure slower than this means silence, not "refused"
SMS_WAIT = 90      # seconds to wait for a text to go
MAX_TEXTS = 12     # in 24 hours, so a fault cannot empty the SIM
MAX_THINGS = 50
DATA = u'c:\\data\\'
ART = u'c:\\data\\n95watch\\'
CARDS = [u'e:\\', u'e:\\Others\\', u'e:\\Data\\', u'c:\\data\\', u'c:\\data\\Others\\']
AP_FILE = DATA + u'n95watch_ap.txt'
OWNER_FILE = DATA + u'n95watch_owner.txt'
LOG_FILE = DATA + u'n95watch_log.txt'
LIST_FILE = DATA + u'n95watch_list.txt'
SPARE_FILE = DATA + u'n95watch_list2.txt'
SET_FILE = DATA + u'n95watch_set.txt'
INTERNET = [('1.1.1.1', 443), ('8.8.8.8', 53)]

TYPES = [('Website', 80), ('Secure website', 443), ('Jellyfin', 8096), ('Plex', 32400),
         ('Home Assistant', 8123), ('Pi-hole', 80), ('Proxmox', 8006), ('Portainer', 9443),
         ('Sonarr', 8989), ('Radarr', 7878), ('Windows or NAS share', 445),
         ('Linux server (SSH)', 22), ('Router', 80), ('Something else', 0)]
ICONS = ['server', 'screen', 'globe', 'router', 'house', 'lock']
WORDS = [('router', 3), ('gateway', 3), ('switch', 3), ('home assistant', 4), ('jellyfin', 1), ('plex', 1),
         ('emby', 1), ('kodi', 1), ('sonarr', 1), ('radarr', 1), ('tv', 1), ('tunarr', 1), ('media', 1), ('ssh', 5),
         ('vpn', 5), ('nas', 0), ('server', 0), ('proxmox', 0)]
PORTS = {22: 5, 445: 0, 8006: 0, 8096: 1, 32400: 1, 8123: 4, 53: 3}

UP_KEY, DOWN_KEY, SELECT_KEY = 63497, 63498, 63557
WHITE, PALE, BLUE = 0xffffff, 0xd9ecff, 0x9bc5f2
DARK, DARKRED, PINK = 0x020b1c, 0x4a0409, 0xffd0cd


# ---- small tools ----
def safe(f):
    try:
        return int(f())
    except:
        return -1


def why(err):
    try:
        return err.__class__.__name__ + ' ' + str(err)
    except:
        return 'error'


def uni(text):
    if type(text) == type(u''):
        return text
    for code in ('utf-8', 'latin-1'):
        try:
            return unicode(text, code)
        except:
            pass
    return u'?'


def plain(text, most=150):
    # only letters that every phone network can send
    out = ''
    for c in uni(text)[:most]:
        if ord(c) >= 32 and ord(c) < 127 and c != u'`':
            out = out + str(c)
        else:
            out = out + '?'
    return out


def clean(text):
    out = ''
    for c in plain(text, 60):
        if c.isalnum():
            out = out + c
        else:
            out = out + '_'
    return out


def number_only(text):
    out = ''
    for c in uni(text):
        if c >= u'0' and c <= u'9':
            out = out + str(c)
    return out


def same_number(a, b):
    # the last 8 digits, so 07... and +447... are the same phone
    a, b = number_only(a), number_only(b)
    return len(a) >= 6 and a[-8:] == b[-8:]


def full_number(text):
    n = number_only(text)
    if len(n) < 6 or len(n) > 15:
        return ''
    if uni(text).strip()[:1] == u'+':
        return '+' + n
    if n[:2] == '07' and len(n) == 11:
        return '+44' + n[1:]
    return n


def read(name):
    try:
        f = open(name, 'rb')
        t = f.read()
        f.close()
        return t
    except:
        return ''


def write(name, text, mode='wb'):
    try:
        f = open(name, mode)
        f.write(text)
        f.close()
        return 1
    except:
        return 0


def good_host(text):
    # numbers only: looking up a name can freeze an old phone when the network is down
    parts = plain(text).strip().split('.')
    if len(parts) != 4:
        return ''
    out = []
    for p in parts:
        if not p.isdigit() or len(p) > 3 or int(p) > 255:
            return ''
        out.append(str(int(p)))
    return '.'.join(out)


def good_port(text):
    t = plain(text).strip()
    if t.isdigit() and len(t) < 6 and int(t) > 0 and int(t) < 65536:
        return int(t)
    return 0


def at_home(host):
    # is this address inside the home network (or a private one such as Tailscale)?
    a, b = map(int, host.split('.')[:2])
    return a in (10, 127) or (a, b) in ((192, 168), (169, 254)) or \
        (a == 172 and b >= 16 and b < 32) or (a == 100 and b >= 64 and b < 128)


def clock(when, now=None):
    if not when:
        return u'-'
    if now is None:
        now = time.time()
    if time.localtime(when)[:3] == time.localtime(now)[:3]:
        return unicode(time.strftime('%H:%M', time.localtime(when)))
    return unicode(time.strftime('%d %b %H:%M', time.localtime(when)))


# ---- the things we watch ----
class Thing:
    """One service. A server is a Thing too: port 0 and a list of services in .kids"""

    def __init__(self, name, host, port=0):
        self.name = uni(name).strip()[:30]
        self.host = host
        self.port = port
        self.kids = []
        self.state = 'wait'       # wait, up, down, skip (its server is down)
        self.new = 'wait'
        self.streak = 0
        self.told = 'up'          # what the owner knows
        self.since = 0
        self.fault = 0
        self.texted = 0
        self.hours = [0] * 24     # 0 not checked, 1 fine, 2 had a fault
        self.hour = 0

    def note(self, now):
        if self.new == self.state:
            self.streak = self.streak + 1
        else:
            self.state = self.new
            self.streak = 1
            self.since = now
            if self.new == 'down':
                self.fault = now
        self.roll(now)
        if self.new == 'down':
            self.hours[23] = 2
        elif self.new == 'up' and not self.hours[23]:
            self.hours[23] = 1

    def roll(self, now):
        h = int(now / 3600)
        steps = h - self.hour
        if steps < 0 or steps > 24:
            steps = 24
        if steps:
            self.hours = (self.hours + [0] * steps)[-24:]
        self.hour = h

    def icon(self):
        if self.kids:
            return 0
        n = self.name.lower()
        for word, i in WORDS:
            if n.find(unicode(word)) >= 0:
                return i
        return PORTS.get(self.port, 2)


def parse_list(text):
    """Read a list file. Returns (servers, options, problems)."""
    servers, options, problems = [], {}, []
    server = None
    count = n = 0
    if text[:3] == '\xef\xbb\xbf':
        text = text[3:]
    for line in uni(text).replace(u'\r', u'\n').split(u'\n'):
        line = line.strip()
        if line:
            n = n + 1
        if not line or line[:1] == u'#':
            continue
        bits = line.split(u'=')
        if len(bits) == 2 and bits[0].strip().lower() in (u'report', u'internet'):
            options[str(bits[0].strip().lower())] = plain(bits[1]).strip()
            continue
        if line[:1] == u'[' and line.find(u']') > 1:
            cut = line.find(u']')
            name = line[1:cut].strip()
            rest = line[cut + 1:].replace(u':', u',').split(u',')
            host = good_host(rest[0])
            port = 0
            if len(rest) > 1:
                port = good_port(rest[1])
            if not host or not name or len(rest) > 2 or (len(rest) == 2 and not port):
                problems.append(line)
                server = None
                continue
            server = None
            for s in servers:
                if s.host == host:
                    server = s
            if server is None:
                server = Thing(name, host)
                servers.append(server)
        else:
            rest = line.split(u',')
            name = u','.join(rest[:-1]).strip()
            port = good_port(rest[-1])
            if server is None or not name or not port:
                problems.append(line)
                continue
        if port:
            count = count + 1
            if count > MAX_THINGS:
                problems.append(u'more than %d services' % MAX_THINGS)
                break
            server.kids.append(Thing(name, server.host, port))
    for s in servers:
        if not s.kids:
            problems.append(s.name + u' has no port')
    keep = []
    for s in servers:
        if s.kids:
            keep.append(s)
    return keep, options, problems


def make_list(servers, options):
    out = u'# N95 Watch list\r\n'
    keys = options.keys()
    keys.sort()
    for k in keys:
        out = out + unicode(k) + u' = ' + unicode(options[k]) + u'\r\n'
    for s in servers:
        out = out + u'\r\n[' + s.name + u'] ' + unicode(s.host) + u'\r\n'
        for t in s.kids:
            out = out + t.name + u', ' + unicode(str(t.port)) + u'\r\n'
    return out.encode('utf-8')


# ---- network ----
class Link:
    """One connection. Every step has a callback, so a dead link cannot freeze us.
    With a path: fetch that page. Without: only see if the other end answers."""

    def __init__(self, apo, where, path=None):
        self.apo = apo
        self.where = where
        self.path = path
        self.got = ''
        self.error = None
        self.done = 0
        self.took = 0
        self.lock = e32.Ao_lock()
        self.timer = e32.Ao_timer()
        self.sock = None

    def run(self):
        began = time.time()
        self.timer.after(GIVE_UP, self.late)
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0, self.apo)
            self.sock.connect(self.where, self.connected)
        except Exception, err:
            self.finish(why(err))
        if not self.done:
            self.lock.wait()
        self.timer.cancel()
        try:
            if self.sock:
                self.sock.close()
        except:
            pass
        self.sock = None
        self.took = time.time() - began
        if self.error == 'timeout' or self.took < 0:
            self.took = GIVE_UP
        return self.error

    def finish(self, error):
        if not self.done:
            self.done = 1
            self.error = error
            self.lock.signal()

    def late(self):
        self.finish('timeout')

    def failed(self, result):
        if type(result) == type(()) and result and result[0]:
            try:
                self.finish('net ' + ' '.join(map(str, result))[:60])
            except:
                self.finish('net error')
            return 1
        return 0

    def connected(self, result=None):
        if self.done or self.failed(result):
            return
        if self.path is None:
            self.finish(None)
            return
        try:
            self.sock.send('GET ' + self.path + ' HTTP/1.0\r\nHost: ' + self.where[0] +
                           '\r\n\r\n', 0, self.sent)
        except Exception, err:
            self.finish(why(err))

    def sent(self, result=None):
        if self.done or self.failed(result):
            return
        self.more()

    def more(self):
        try:
            self.sock.recv(512, 0, self.received)
        except Exception, err:
            self.finish(why(err))

    def received(self, data=None):
        if self.done:
            return
        ended = 0
        if type(data) == type('') and data:
            self.got = self.got + data
        else:
            ended = 1              # the other end closed, or an error
        cut = self.got.find('\r\n\r\n')
        size = -1
        if cut >= 0:
            for line in self.got[:cut].split('\r\n'):
                if line[:15].lower() == 'content-length:' and line[15:].strip().isdigit():
                    size = int(line[15:].strip())
        if cut >= 0 and ((size >= 0 and len(self.got) >= cut + 4 + size) or (ended and size < 0)):
            if self.got[:12].split(' ')[-1][:3] == '200':
                self.finish(None)
            else:
                self.finish('page ' + self.got[9:12])
        elif ended or len(self.got) > 20000:
            self.finish('bad answer')
        else:
            self.more()

    def page(self):
        return self.got[self.got.find('\r\n\r\n') + 4:]


# ---- sound ----
class Beeper:
    """Plays without waiting, so a stuck sound can never stop the alarm."""

    def __init__(self):
        self.players = {}
        try:
            import audio
            for name in ('down', 'up'):
                s = audio.Sound()
                s._player.bind(self.event)
                s._player.open_file(ART + unicode(name) + u'.wav')
                self.players[name] = s
            self.ready = audio.EOpen
        except:
            self.players = {}

    def event(self, before, after, err):
        pass

    def play(self, name):
        try:
            if sysinfo.active_profile() in ('silent', 'meeting'):
                return 0
        except:
            pass
        try:
            s = self.players[name]
            if s.state() != self.ready:
                return 0
            s.set_volume(max(1, int(s.max_volume() / 3)))
            s._player.play(0, 0)
            return 1
        except:
            return 0


# ---- screen ----
class Screen:
    """Draws one 240x320 picture in memory, then puts it on the phone."""

    def __init__(self):
        try:
            self.img = graphics.Image.new((240, 320), 'RGB')
        except:
            self.img = graphics.Image.new((240, 320))
        self.art = {}
        self.missing = ''
        self.bold = graphics.FONT_BOLD | graphics.FONT_ANTIALIAS
        self.book = graphics.FONT_ANTIALIAS
        for a in ('big', 'long', 'info'):
            for b in ('ok', 'down', 'wait'):
                self.load(a + '_' + b)
        self.load('bits')

    def load(self, name):
        try:
            self.art[name] = graphics.Image.open(ART + unicode(name) + u'.png')
        except Exception, err:     # plain colours are used in its place
            self.missing = name + ' ' + why(err)

    def back(self, name):
        if self.art.has_key(name):
            self.img.blit(self.art[name])
        else:
            self.img.clear(0x07214d)

    def bit(self, x, y, box):
        if self.art.has_key('bits'):
            self.img.blit(self.art['bits'], target=(x, y), source=((box[0], box[1]), (box[2], box[3])))

    def width(self, text, font):
        try:
            return self.img.measure_text(text, font)[1]
        except:
            return int(len(text) * font[1] * 0.5)

    def fit(self, text, font, most):
        if self.width(text, font) <= most:
            return text
        while text and self.width(text + u'..', font) > most:
            text = text[:-1]
        return text.strip() + u'..'

    def text(self, x, y, words, size, color=WHITE, bold=1, right=0, most=240, shade=DARK):
        """x, y = left (or right) end of the line the letters stand on."""
        font = (None, size, (self.book, self.bold)[bold])
        words = self.fit(uni(words), font, most)
        if right == 1:
            x = x - self.width(words, font)
        elif right == 2:
            x = x - self.width(words, font) / 2
        if shade is not None:
            self.img.text((x, y + 1), words, shade, font)
        self.img.text((x, y), words, color, font)


class App:
    def __init__(self):
        self.running = 1
        self.wake = None
        self.jobs = []            # things to do: 'check', 'test', ('sms', id)
        self.start = int(time.time())
        self.number = 0
        self.fails = 0
        self.last_error = ''
        self.servers = []
        self.options = {}
        self.net = Thing(u'Internet', INTERNET[0][0], INTERNET[0][1])
        self.home = 0             # checks in a row where nothing answered
        self.back_home = 0
        self.told_home = 0
        self.checked = 0
        self.report_line = ''
        self.outbox = []          # [text, tries, things]
        self.sent_at = []
        self.flash = ''
        self.inbox = None
        self.set = {'quiet_from': 23, 'quiet_to': 7, 'beep': 1, 'web': 'http://192.168.1.'}
        self.pick = None          # the chosen line
        self.top = 0
        self.info = None          # the thing on the details screen
        self.front = 1
        self.ticker = None
        self.screen = None
        self.canvas = None
        self.drawn_badly = 0

    # ---- lists ----
    def net_on(self):
        return self.options.get('internet', 'on').lower() != 'off'

    def things(self):
        out = []
        for s in self.servers:
            if len(s.kids) > 1:
                out.append(s)
            out.extend(s.kids)
        if self.net_on():
            out.append(self.net)
        return out

    def rows(self):
        bad, rest = [], []
        for t in self.things():
            if t.state == 'down':
                bad.append(t)
            else:
                rest.append(t)
        return bad + rest

    def count(self, state):
        n = 0
        for t in self.things():
            if t.state == state and not (state == 'up' and t.kids):
                n = n + 1
        return n

    def services(self):
        n = 0
        for s in self.servers:
            n = n + len(s.kids)
        return n

    def save(self):
        text = make_list(self.servers, self.options)
        write(SPARE_FILE, text)
        if not write(LIST_FILE, text):
            appuifw.note(u'The list was not saved', 'error')

    def load(self):
        for name in (LIST_FILE, SPARE_FILE):
            servers, options, problems = parse_list(read(name))
            if servers or options:
                self.servers, self.options = servers, options
                break
        for line in read(SET_FILE).split('\n'):
            bits = line.strip().split('=')
            if len(bits) == 2 and self.set.has_key(bits[0]):
                if bits[0] == 'web':
                    self.set['web'] = bits[1]
                elif bits[1].isdigit():
                    self.set[bits[0]] = int(bits[1])

    def save_set(self):
        out = ''
        for k in self.set.keys():
            out = out + k + '=' + str(self.set[k]) + '\n'
        write(SET_FILE, out)

    # ---- drawing ----
    def draw(self, flash=None):
        if flash is not None:
            self.flash = flash
        if not self.screen:
            return
        try:
            if self.info:
                self.draw_info(self.info)
            else:
                self.draw_list()
            self.show()
        except Exception, err:
            if not self.drawn_badly:      # the alarm goes on, even with a bad screen
                self.log('draw ' + why(err))
            self.drawn_badly = 1

    def show(self, rect=None):
        if self.screen and self.canvas and self.front:
            size = self.canvas.size
            if size[0] == 240 and size[1] == 320:
                self.canvas.blit(self.screen.img)
            else:
                self.canvas.blit(self.screen.img, target=((0, 0), size), scale=1)

    def frame(self, left, right):
        s = self.screen
        s.text(27, 18, u'N95 Watch', 15, 0xf0f7ff, most=80)
        s.text(158, 18, time.strftime('%H:%M'), 15, right=1)
        level = safe(sysinfo.battery)
        if level >= 0:
            color = 0x24c766
            if level <= 30:
                color = 0xee2b2b
            s.img.rectangle((168, 10, 169 + int(level * 22 / 100), 17), fill=color)
            s.text(235, 18, '%d%%' % level, 14, PALE, right=1)
        bars = safe(sysinfo.signal)
        for i in range(4):
            color = 0x34588c
            if bars > i * 2:
                color = WHITE
            s.img.rectangle((7 + i * 4, 17 - i * 3, 10 + i * 4, 21), fill=color)
        s.text(9, 312, left, 17)
        s.text(231, 312, right, 17, right=1)
        if self.flash:
            s.text(125, 311, self.flash, 13, BLUE, 0, right=2, most=100)

    def headline(self):
        """(look, title, second line, third line)"""
        down = []
        for t in self.things():
            if t.state == 'down':
                down.append(t)
        up = self.count('up')
        if self.home:
            return 'down', u'NO ANSWER', u'Nothing at home', u'Checked ' + clock(self.checked)
        if down:
            third = u'%d up' % up
            if down[0].texted >= down[0].since:
                third = u'Text sent ' + clock(down[0].texted)
            title = u'%d DOWN' % len(down)
            if len(down) == 1:
                title = down[0].name + u' DOWN'
            return 'down', title, u'Since ' + clock(down[0].since), third
        if not self.checked:
            return 'wait', u'Checking', u'Please wait', u''
        return 'ok', u'ALL OK', u'Checked ' + clock(self.checked), u'%d of %d up' % (
            up, self.services() + self.net_on())

    def draw_list(self):
        s = self.screen
        rows = self.rows()
        if self.pick not in rows:
            self.pick = None
        at = 0
        if self.pick:
            at = rows.index(self.pick)
        long = len(rows) > 4
        look, title, second, third = self.headline()
        shade = DARK
        if look == 'down':
            shade = DARKRED
        if long:
            s.back('long_' + look)
            right = u'%d up, %s' % (self.count('up'), clock(self.checked))
            if self.home:
                right = u'since ' + clock(self.servers[0].since)
            if not self.checked:
                right = u''
            n = self.count('down')
            if look == 'down' and not self.home:
                title = u'%d DOWN' % n
            s.text(45, 59, title, 20, shade=shade, most=100)
            s.text(224, 58, right, 14, (PALE, PINK)[look == 'down'], right=1, shade=shade, most=95)
            fits, first, step, high, wide = 6, 81, 34, 33, 209
        else:
            s.back('big_' + look)
            size = 30
            while size > 17 and s.width(title, (None, size, s.bold)) > 144:
                size = size - 2
            s.text(81, 69, title, size, shade=shade, most=146)
            s.text(82, 96, second, 16, (PALE, 0xffe6e4)[look == 'down'], shade=shade, most=144)
            s.text(82, 114, third, 14, (BLUE, PINK)[look == 'down'], 0, shade=shade, most=144)
            fits, first, step, high, wide = 4, 135, 37, 35, 218
        if at < self.top:
            self.top = at
        if at >= self.top + fits:
            self.top = at - fits + 1
        self.top = max(0, min(self.top, len(rows) - fits))
        for i in range(self.top, min(len(rows), self.top + fits)):
            t = rows[i]
            y = first + (i - self.top) * step
            chosen = i == at
            if chosen:
                s.bit(11, y, (0, (0, 36)[long], wide, (0, 36)[long] + high))
            elif i > self.top and i - 1 != at:
                s.img.line((16, y - 1, 11 + wide - 7, y - 1), 0x1c447d)
            col = t.icon() * 24
            base = 70 + chosen * 24
            mid = y + high / 2
            s.bit(16, mid - 11, (col, base, col + 22, base + 22))
            name = t.name
            state = t.state
            if self.home:
                state = 'skip'
            k = {'up': 0, 'down': 1, 'wait': 2, 'skip': 3}[state]
            if long and state != 'down':
                s.bit(192, mid - 11, (k * 24, 118 + chosen * 24, k * 24 + 22, 140 + chosen * 24))
                room = 146
            else:
                s.bit(11 + wide - 68, mid - 11, (k * 66, 166 + chosen * 24, k * 66 + 64, 188 + chosen * 24))
                room = 11 + wide - 72 - 43
            s.text(43, mid + 5, name, 17, (0xebf3ff, WHITE)[chosen], most=room)
        if long and len(rows) > fits:
            tall = max(20, 196 * fits / len(rows))
            y = 84 + (196 - tall) * self.top / (len(rows) - fits)
            s.img.rectangle((223, y, 228, y + tall), fill=0x4ba0ff)
        self.frame(u'Options', u'Exit')

    def draw_info(self, t):
        s = self.screen
        look = {'up': 'ok', 'down': 'down'}.get(t.state, 'wait')
        shade = DARK
        if look == 'down':
            shade = DARKRED
        s.back('info_' + look)
        col = t.icon() * 24
        s.bit(16, 48, (col, {'ok': 214, 'down': 238, 'wait': 214}[look], col + 22, {'ok': 236, 'down': 260, 'wait': 236}[look]))
        word = {'up': u'UP', 'down': u'DOWN', 'skip': u'OFF', 'wait': u'WAIT'}[t.state]
        room = 170 - s.width(word, (None, 17, s.bold))
        size = 21
        while size > 15 and s.width(t.name, (None, size, s.bold)) > room:
            size = size - 1
        s.text(45, 65, t.name, size, shade=shade, most=room)
        s.text(223, 65, word, 17, right=1, shade=shade)
        if t.kids:
            second = (u'Services', unicode(str(len(t.kids))))
        else:
            second = (u'Port', unicode(str(t.port)))
        lines = [(u'Address', unicode(t.host)), second,
                 ({'up': u'Up since', 'down': u'Down since'}.get(t.state, u'Since'), clock(t.since)),
                 (u'Text sent', clock(t.texted)), (u'Last fault', clock(t.fault))]
        for i in range(5):
            y = 111 + i * 27
            s.text(18, y, lines[i][0], 15, BLUE, 0, most=85)
            s.text(222, y, lines[i][1], 16, 0xf0f7ff, right=1, most=125)
        s.text(18, 246, u'Last 24 hours', 14, BLUE, 0)
        t.roll(time.time())
        for i in range(24):
            x = 18 + int(i * 8.55)
            s.img.rectangle((x, 254, x + 7, 274), fill=(0x1c335c, 0x1ba854, 0xe0303a)[t.hours[i]])
        self.frame(u'Options', u'Back')

    def tick(self):
        # keeps the clock right, only while somebody can see it
        if self.front and self.running:
            self.draw()
            self.ticker.after(61 - time.localtime()[5], self.tick)

    def focus(self, on):
        self.front = on
        if self.ticker:
            self.ticker.cancel()
            if on:
                self.tick()

    # ---- keys ----
    def move(self, by):
        if self.info:
            return
        rows = self.rows()
        if not rows:
            return
        at = 0
        if self.pick in rows:
            at = rows.index(self.pick)
        self.pick = rows[(at + by) % len(rows)]
        self.draw()

    def open_info(self):
        rows = self.rows()
        if self.info or not rows:
            return
        if self.pick not in rows:
            self.pick = rows[0]
        self.info = self.pick
        self.draw()

    def right_key(self):
        if self.info:
            self.info = None
            self.draw()
        elif appuifw.query(u'Stop the alarm?', 'query'):
            self.running = 0
            self.poke()

    # ---- log and texts ----
    def log(self, text):
        try:
            if os.path.getsize(LOG_FILE) > 60000:
                os.remove(LOG_FILE)
        except:
            pass
        write(LOG_FILE, time.strftime('%d/%m %H:%M:%S ') + plain(text, 300) + '\n', 'ab')

    def texts_today(self):
        now = time.time()
        keep = []
        for t in self.sent_at:
            if abs(now - t) < 86400:
                keep.append(t)
        self.sent_at = keep
        return len(keep)

    def send(self, text):
        """Send one text to the owner. Returns 1 if the phone says it went."""
        lock = e32.Ao_lock()
        timer = e32.Ao_timer()
        result = []
        good = (_messaging.ESent, _messaging.EDeleted)
        bad = (_messaging.ESendFailed, _messaging.EScheduleFailed,
               _messaging.ENoServiceCentre, _messaging.EFatalServerError)

        def event(state):
            if result:
                return
            if state in good:
                result.append(1)
                lock.signal()
            elif state in bad:
                result.append(0)
                lock.signal()

        def late():
            if not result:
                result.append(0)
                lock.signal()

        timer.after(SMS_WAIT, late)
        try:
            # not messaging.sms_send: that one waits for ever if the network is silent
            self.message = _messaging.Messaging(self.owner, unicode(text), u'',
                                                _messaging.EEncoding7bit, event)
        except Exception, err:
            self.log('text ' + why(err))
            if not result:
                result.append(0)
                lock.signal()
        lock.wait()
        timer.cancel()
        return result[0]

    def tell(self, text, things=[]):
        self.outbox.append([time.strftime('%H:%M ') + plain(text, 130), 0, things])

    def flush(self):
        while self.outbox:
            item = self.outbox[0]
            if self.texts_today() >= MAX_TEXTS:
                self.log('text limit: ' + item[0])
                self.draw('Text limit')
                self.outbox = []
                return
            self.draw('Sending text')
            item[1] = item[1] + 1
            words = item[0]
            if self.texts_today() == MAX_TEXTS - 1:
                words = words + ' Last text today.'
            if self.send(words):
                self.sent_at.append(time.time())
                for t in item[2]:
                    t.texted = time.time()
                self.log('sent: ' + words)
                self.draw('')
                del self.outbox[0]
            elif item[1] >= 5:
                self.log('gave up: ' + item[0])
                self.draw('Text not sent')
                del self.outbox[0]
            else:
                self.draw('Text: trying again')
                return

    def arrived(self, sms_id):
        self.jobs.append(('sms', sms_id))
        self.poke()

    def read_text(self, sms_id):
        try:
            who = self.inbox.address(sms_id)
            words = self.inbox.content(sms_id).strip().lower()
        except Exception, err:
            self.log('inbox ' + why(err))
            return
        if same_number(who, self.owner) and words[:6] == u'status':
            self.one_check()
            text = self.summary()
            if self.report_line:
                text = text + self.report_line[:60] + '. '
            self.tell(text + 'Phone battery %d%%.' % safe(sysinfo.battery))

    def names(self, things, most):
        out = u''
        n = 0
        for t in things:
            name = t.name
            if t.kids:
                name = name + u' (%d services)' % len(t.kids)
            if out and len(out) + len(name) > most:
                return out + u' +%d more' % (len(things) - n)
            if out:
                out = out + u', '
            out = out + name
            n = n + 1
        return out

    def summary(self):
        if self.home:
            return u'Nothing at home answers. '
        down = []
        for t in self.things():
            if t.state == 'down':
                down.append(t)
        if down:
            return u'DOWN: ' + self.names(down, 50) + u'. %d up. ' % self.count('up')
        return u'All OK, %d up. ' % self.count('up')

    # ---- checks ----
    def try_one(self, where):
        link = Link(self.apo, where)
        error = link.run()
        if error is not None:
            self.fails = self.fails + 1
            self.last_error = error
            self.log('%s:%d %s %.1fs' % (where[0], where[1], error, link.took))
        return error is None, link.took

    def step(self):
        self.done_now = self.done_now + 1
        if self.front:
            self.draw('Check %d of %d' % (self.done_now, self.services() + self.net_on()))

    def check_server(self, s):
        # the ones that answered last time go first: if they are silent, the server is off
        order = []
        for t in s.kids:
            if t.state == 'up':
                order.append(t)
        for t in s.kids:
            if t.state != 'up':
                order.append(t)
        answered = silent = tried = 0
        for t in order:
            if not answered and silent >= 3:
                break
            self.step()
            ok, took = self.try_one((t.host, t.port))
            tried = tried + 1
            if ok:
                answered = answered + 1
                t.new = 'up'
            else:
                t.new = 'down'
                if took >= SLOW:
                    silent = silent + 1
        s.new = 'up'
        if order and not answered:
            s.new = 'down'
            if len(order) > 1:         # one text for the server, not one for each service
                for t in order:
                    t.new = 'skip'
        return answered

    def one_check(self):
        self.number = self.number + 1
        self.done_now = 0
        servers = self.servers[:]
        heard = 0
        for s in servers:
            heard = heard + self.check_server(s)
        net = 0
        if self.net_on():
            self.step()
            for place in INTERNET:
                if not net:
                    net = self.try_one(place)[0]
            self.net.new = ('down', 'up')[net]
            if not net:                    # do not blame servers that we cannot reach
                for s in servers:
                    if s.new == 'down' and not at_home(s.host):
                        for t in [s] + s.kids:
                            t.new = 'skip'
        now = time.time()
        lost = servers and not heard and not net and (self.net_on() or len(servers) > 1)
        if lost:
            self.home = self.home + 1
            self.back_home = 0
            for s in servers:
                if self.home == 1:
                    s.since = now
        else:
            self.home = 0
            self.back_home = self.back_home + 1
            for s in servers:
                s.note(now)
                for t in s.kids:
                    t.note(now)
            if self.net_on():
                self.net.note(now)
        self.checked = now
        self.draw('')
        self.report()

    def decide(self):
        if self.home:
            if self.home >= 3 and not self.told_home:      # less can be a short Wi-Fi drop
                self.told_home = 1
                self.tell('Nothing at home answers. Power cut, router or Wi-Fi fault.')
                self.alert('down')
            return
        words = u''
        if self.told_home:
            if self.back_home < 2:
                return
            self.told_home = 0
            words = u'Home answers again. '
        down, up, bad = [], [], 0
        for t in self.things():
            if t.streak >= 2 and t.state == 'down' and t.told == 'up':
                t.told = 'down'
                down.append(t)
            elif t.streak >= 2 and t.state == 'up' and t.told == 'down':
                t.told = 'up'
                up.append(t)
            if t.told == 'down':
                bad = bad + 1
        if down:
            words = words + u'DOWN: ' + self.names(down, 55) + u'. '
        if up:
            words = words + u'UP again: ' + self.names(up, 35) + u'. '
        if words:
            if not bad:
                words = words + u'All OK.'
            self.tell(words, down + up)
            self.alert(('up', 'down')[len(down) > 0])

    def alert(self, sound):
        try:
            e32.reset_inactivity()         # lights the screen
        except:
            pass
        hour = time.localtime()[3]
        a, b = self.set['quiet_from'], self.set['quiet_to']
        if a <= b:
            quiet = hour >= a and hour < b
        else:
            quiet = hour >= a or hour < b
        if self.set['beep'] and not quiet:
            if self.beeper.play(sound):
                self.log('beep ' + sound)

    def waiting(self):
        """Has something changed that the owner does not know yet?"""
        if self.outbox or self.home or self.told_home:
            return 1
        for t in self.things():
            if (t.state == 'down' and t.told == 'up') or (t.state == 'up' and t.told == 'down'):
                return 1
        return 0

    def report(self):
        """Tell the optional server part that this phone is alive."""
        bits = self.options.get('report', '').split(':')
        if len(bits) != 2 or not good_host(bits[0]) or not good_port(bits[1]):
            return
        code = 'OK'
        if self.home:
            code = 'HOME'
        elif self.count('down'):
            code = 'DOWN%d' % self.count('down')
        path = '/b?t=%d&n=%d&b=%d&s=%d&r=%d&f=%d&v=%s&x=%d&w=%s&e=%s' % (
            self.start, self.number, safe(sysinfo.battery), safe(sysinfo.signal),
            safe(sysinfo.free_ram), self.fails, VERSION, self.texts_today(), code, clean(self.last_error))
        link = Link(self.apo, (good_host(bits[0]), good_port(bits[1])), path)
        self.report_line = ''
        if link.run() is None:
            self.last_error = ''
            lines = link.page().split('\n')
            if len(lines) > 2 and lines[0] == 'OK':
                self.report_line = plain(lines[1], 90)

    def rejoin(self):
        self.draw('Joining Wi-Fi')
        try:
            self.apo.stop()
        except:
            pass
        e32.ao_sleep(5)
        try:
            self.apo.start()
            self.draw('Joined Wi-Fi')
        except Exception, err:
            self.log('join ' + why(err))
            self.draw('No Wi-Fi')

    # ---- waiting ----
    def poke(self):
        if self.wake:
            self.wake.signal()

    def pause(self, seconds):
        if self.jobs or not self.running:
            return
        self.wake = e32.Ao_lock()
        timer = e32.Ao_timer()
        timer.after(max(1, seconds), self.wake.signal)
        self.wake.wait()
        timer.cancel()
        self.wake = None

    def ask_job(self, job):
        if job not in self.jobs:
            self.jobs.append(job)
        self.poke()

    # ---- menus ----
    def menu(self):
        return [(u'Check now', lambda: self.ask_job('check')),
                (u'Add a service', self.add),
                (u'Change this one', self.change),
                (u'Remove this one', self.remove),
                (u'Load a list', self.load_list),
                (u'Send a test text', lambda: self.ask_job('test')),
                (u'Settings', ((u'My number', self.new_number),
                               (u'Beeps on or off', self.set_beep),
                               (u'Quiet hours', self.set_quiet),
                               (u'Internet check', self.set_net),
                               (u'Wi-Fi network', self.set_wifi))),
                (u'About', self.about)]

    def about(self):
        appuifw.note(u'N95 Watch 3. Press the menu key to hide it. It goes on checking.', 'info')

    def prefix(self):
        # the first three numbers of the home network
        ip = ''
        if self.servers:
            ip = self.servers[-1].host
        else:
            try:
                ip = good_host(self.apo.ip())
            except:
                pass
        if not ip or ip == '0.0.0.0':
            ip = '192.168.1.1'
        return unicode('.'.join(ip.split('.')[:3]) + '.')

    def form(self, name, host, port):
        """Ask name, address and port, then test. Returns the three, or None."""
        name = appuifw.query(u'Name', 'text', uni(name))
        if not name or not name.strip():
            return None
        name = name.replace(u'[', u'(').replace(u']', u')').replace(u'=', u'-').replace(u'#', u'-').strip()[:30]
        while 1:
            host = appuifw.query(u'Address, for example 192.168.1.10', 'text', uni(host))
            if host is None:
                return None
            if good_host(host):
                break
            appuifw.note(u'Use four numbers with dots', 'error')
        host = good_host(host)
        while 1:
            if port:
                port = appuifw.query(u'Port', 'number', port)
            else:
                port = appuifw.query(u'Port', 'number')
            if port is None:
                return None
            if port > 0 and port < 65536:
                break
            appuifw.note(u'A port is 1 to 65535', 'error')
        self.draw('Testing')
        ok = Link(self.apo, (host, port)).run() is None
        self.draw('')
        if ok:
            appuifw.note(name + u' answers', 'conf')
        elif not appuifw.query(u'No answer. Save it anyway?', 'query'):
            return None
        return name, host, port

    def put(self, thing):
        for s in self.servers:
            if s.host == thing.host:
                if len(s.kids) == 1:
                    old = u'Server ' + unicode(s.host.split('.')[3])
                    n = appuifw.query(u'Two services at ' + unicode(s.host) + u'. Name of this server?', 'text', old)
                    s.name = ((n or u'').replace(u'[', u'(').replace(u']', u')').strip() or old)[:30]
                s.kids.append(thing)
                return
        s = Thing(thing.name, thing.host)
        s.kids.append(thing)
        self.servers.append(s)

    def add(self):
        if self.services() >= MAX_THINGS:
            appuifw.note(u'The list is full', 'error')
            return
        i = appuifw.selection_list([unicode(t[0]) for t in TYPES], 1)
        if i is None:
            return
        name = TYPES[i][0]
        if not TYPES[i][1]:
            name = ''
        got = self.form(name, self.prefix(), TYPES[i][1])
        if got:
            t = Thing(got[0], got[1], got[2])
            self.put(t)
            self.pick = t
            self.changed()

    def changed(self):
        self.save()
        self.draw()
        self.ask_job('check')

    def chosen(self):
        t = self.info or self.pick
        rows = self.rows()
        if t is None and rows:
            t = rows[0]
        if t is self.net:
            appuifw.note(u'Use Settings, Internet check', 'info')
            return None
        return t

    def take_out(self, t):
        for s in self.servers[:]:
            if s is t:
                self.servers.remove(s)
            elif t in s.kids:
                s.kids.remove(t)
                if not s.kids:
                    self.servers.remove(s)

    def change(self):
        t = self.chosen()
        if t is None:
            return
        if t.kids:
            n = appuifw.query(u'Name of this server', 'text', t.name)
            if n and n.strip():
                t.name = n.replace(u'[', u'(').replace(u']', u')').strip()[:30]
                self.changed()
            return
        got = self.form(t.name, t.host, t.port)
        if got:
            new = Thing(got[0], got[1], got[2])
            if new.host == t.host:
                for s in self.servers:
                    if t in s.kids:
                        if len(s.kids) == 1:
                            s.name = new.name
                        s.kids[s.kids.index(t)] = new
            else:
                self.take_out(t)
                self.put(new)
            self.info = None
            self.pick = new
            self.changed()

    def remove(self):
        t = self.chosen()
        if t is None:
            return
        words = u'Remove ' + t.name + u'?'
        if t.kids:
            words = u'Remove ' + t.name + u' and its %d services?' % len(t.kids)
        if appuifw.query(words, 'query'):
            self.take_out(t)
            self.info = self.pick = None
            self.changed()

    def load_list(self):
        i = appuifw.popup_menu([u'From a web address', u'From the phone or card'], u'Load a list')
        if i is None:
            return
        if i == 0:
            url = appuifw.query(u'Web address of the list', 'text', unicode(self.set['web']))
            if not url:
                return
            url = plain(url).strip()
            rest = url
            if url[:7].lower() == 'http://':
                rest = url[7:]
            cut = (rest + '/').find('/')
            bits = (rest[:cut] + ':80').split(':')
            host, port, path = good_host(bits[0]), good_port(bits[1]), rest[cut:] or '/'
            if not host or not port or path.find(' ') >= 0:
                appuifw.note(u'Use an address like http://192.168.1.10/n95watch.txt', 'error')
                return
            self.draw('Loading')
            link = Link(self.apo, (host, port), path)
            error = link.run()
            self.draw('')
            if error:
                self.log('list ' + error)
                appuifw.note(u'Not loaded: ' + unicode(error), 'error')
                return
            text = link.page()
            self.set['web'] = url
            self.save_set()
        else:
            found = []
            for d in CARDS:
                try:
                    names = os.listdir(d)
                except:
                    names = []
                for n in names:
                    low = uni(n).lower()
                    if low[:8] == u'n95watch' and low[-4:] == u'.txt' and low[:9] != u'n95watch_':
                        found.append(d + uni(n))
            if not found:
                appuifw.note(u'Put n95watch.txt on the memory card first', 'info')
                return
            k = 0
            if len(found) > 1:
                k = appuifw.popup_menu(found, u'Which file?')
                if k is None:
                    return
            text = read(found[k])
        self.use_list(text)

    def use_list(self, text):
        servers, options, problems = parse_list(text)
        n = 0
        for s in servers:
            n = n + len(s.kids)
        if problems:
            appuifw.note(u'Not used: ' + problems[0][:40], 'error')
        if not n:
            appuifw.note(u'No services in that list', 'error')
            return
        if not appuifw.query(u'Use this list? %d services on %d servers' % (n, len(servers)), 'query'):
            return
        old = {}
        for t in self.things():
            old[(t.host, t.port)] = t
        for s in servers:
            for t in [s] + s.kids:           # keep what we know about the same service
                o = old.get((t.host, t.port))
                if o:
                    for k in ('state', 'new', 'streak', 'told', 'since', 'fault', 'texted', 'hours', 'hour'):
                        setattr(t, k, getattr(o, k))
        self.servers, self.options = servers, options
        self.info = self.pick = None
        self.changed()

    def set_beep(self):
        self.set['beep'] = 1 - self.set['beep']
        self.save_set()
        if self.set['beep']:
            self.beeper.play('up')
        appuifw.note((u'Beeps are off', u'Beeps are on')[self.set['beep']], 'conf')

    def set_quiet(self):
        a = appuifw.query(u'No beeps from this hour (0 to 23)', 'number', self.set['quiet_from'])
        if a is None:
            return
        b = appuifw.query(u'Until this hour (0 to 23)', 'number', self.set['quiet_to'])
        if b is None:
            return
        if a < 0 or a > 23 or b < 0 or b > 23:
            appuifw.note(u'Use 0 to 23', 'error')
            return
        self.set['quiet_from'], self.set['quiet_to'] = a, b
        self.save_set()

    def set_net(self):
        if self.net_on():
            self.options['internet'] = 'off'
        else:
            self.options['internet'] = 'on'
        appuifw.note(u'Internet check is ' + unicode(self.options['internet']), 'conf')
        self.changed()

    def set_wifi(self):
        write(AP_FILE, '')
        appuifw.note(u'Close and open N95 Watch to choose the Wi-Fi', 'info')

    # ---- start ----
    def choose_wifi(self):
        try:
            apid = int(read(AP_FILE))
        except:
            appuifw.note(u'Choose your home Wi-Fi', 'info')
            apid = socket.select_access_point()
            if apid is None:
                return None
            write(AP_FILE, str(apid))
        apo = socket.access_point(apid)
        socket.set_default_access_point(apo)
        return apo

    def ask_owner(self):
        while 1:
            n = appuifw.query(u'Mobile number to text', 'text')
            if n is None:
                return ''
            if full_number(n):
                n = full_number(n)
                write(OWNER_FILE, n)
                return n
            appuifw.note(u'Type a full mobile number', 'error')

    def new_number(self):
        n = self.ask_owner()
        if n:
            self.owner = n

    def main(self):
        appuifw.app.title = u'N95 Watch'
        appuifw.app.exit_key_handler = self.right_key
        for name, value in (('screen', 'full'), ('orientation', 'portrait')):
            try:
                setattr(appuifw.app, name, value)
            except:
                pass
        self.canvas = appuifw.Canvas(redraw_callback=self.show)
        appuifw.app.body = self.canvas
        self.load()
        try:
            self.screen = Screen()
        except Exception, err:
            self.log('screen ' + why(err))
        if self.screen and self.screen.missing:
            self.log('picture ' + self.screen.missing)
        self.draw('')
        self.beeper = Beeper()
        self.apo = self.choose_wifi()
        self.owner = full_number(read(OWNER_FILE)) or self.ask_owner()
        if self.apo is None or not self.owner:
            appuifw.note(u'Not set up. Open N95 Watch again.', 'error')
            appuifw.app.set_exit()
            return
        self.canvas.bind(UP_KEY, lambda: self.move(-1))
        self.canvas.bind(DOWN_KEY, lambda: self.move(1))
        self.canvas.bind(SELECT_KEY, self.open_info)
        appuifw.app.menu = self.menu()
        try:
            appuifw.app.focus = self.focus
        except:
            pass
        self.ticker = e32.Ao_timer()
        self.tick()
        try:
            self.inbox = inbox.Inbox()
            self.inbox.bind(self.arrived)
        except Exception, err:
            self.log('inbox ' + why(err))
        try:
            self.apo.start()
        except Exception, err:
            self.log('join ' + why(err))
        due = 1
        while self.running:
            began = time.time()
            if due:
                self.one_check()
                self.decide()
            while self.jobs:
                job = self.jobs[0]
                del self.jobs[0]
                if job == 'check':
                    self.one_check()
                    self.decide()
                elif job == 'test':
                    self.tell(u'Test from N95 Watch. ' + self.summary())
                else:
                    self.read_text(job[1])
            self.flush()                       # the text goes before any Wi-Fi repair
            if self.home >= 3 and self.home % 3 == 0:
                self.rejoin()
            wait = EVERY
            if self.waiting():
                wait = RETRY
            if self.home > 15 and not self.outbox:
                wait = EVERY                   # a long power cut: save the battery
            took = int(time.time() - began)
            if took < 0 or took > wait:
                took = 0                       # the phone clock was changed
            before = time.time()
            self.pause(wait - took)
            spent = time.time() - before
            due = not self.jobs or spent < 0 or spent >= wait - took - 1
        self.ticker.cancel()
        try:
            self.apo.stop()
        except:
            pass
        appuifw.app.set_exit()


if __name__ == '__main__':
    App().main()

"""Kivy/KivyMD stand-in for HEADLESS regression tests (tests/ only — never shipped:
buildozer.spec excludes tests/). It is an APPROXIMATION of Kivy, NOT a replacement for
running the game on a real device.
Models just enough of Kivy to run GemWheel logic, incl. the Canvas semantics that matter:
 - Widget.add_widget puts the child's canvas INSIDE the parent's canvas
 - Canvas.clear() removes everything except canvas.before / canvas.after
"""
import sys, types, os
from unittest.mock import MagicMock

# ---------- graphics ----------
class Instruction:
    def __init__(self, *a, **k):
        self.__dict__.update(k)
        self._args = a
class InstructionGroup(Instruction):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.children = []
    def add(self, c): self.children.append(c)
    def insert(self, i, c): self.children.insert(i, c)
    def remove(self, c):
        if c in self.children: self.children.remove(c)
    def clear(self): self.children.clear()
    def indexof(self, c): return self.children.index(c) if c in self.children else -1
    def length(self): return len(self.children)
    def __enter__(self): return self
    def __exit__(self, *a): return False
class CanvasBase(InstructionGroup): pass
class Canvas(InstructionGroup):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self._before = None; self._after = None
    @property
    def before(self):
        if self._before is None:
            self._before = CanvasBase(); self.children.insert(0, self._before)
        return self._before
    @property
    def has_before(self): return self._before is not None
    @property
    def after(self):
        if self._after is None:
            self._after = CanvasBase(); self.children.append(self._after)
        return self._after
    def add(self, c):
        if self._after is not None: self.children.remove(self._after)
        self.children.append(c)
        if self._after is not None: self.children.append(self._after)
    def clear(self):
        for c in self.children[:]:
            if c is not self._before and c is not self._after:
                self.children.remove(c)
def _mk(name):
    return type(name, (Instruction,), {})
Color, Ellipse, Line, Rectangle, Triangle, PushMatrix, PopMatrix, Rotate, Translate, RoundedRectangle = (
    _mk(n) for n in "Color Ellipse Line Rectangle Triangle PushMatrix PopMatrix Rotate Translate RoundedRectangle".split())

# ---------- uix ----------
class Widget:
    def __init__(self, **kw):
        self.canvas = Canvas(); self.children = []; self.parent = None
        self.pos = (0, 0); self.size = (100, 100); self.size_hint = (1, 1); self.pos_hint = {}
        self.opacity = 1; self.disabled = False; self._bound = {}; self.ids = MagicMock()
        for k, v in kw.items(): setattr(self, k, v)
    x = property(lambda s: s.pos[0], lambda s, v: setattr(s, "pos", (v, s.pos[1])))
    y = property(lambda s: s.pos[1], lambda s, v: setattr(s, "pos", (s.pos[0], v)))
    width = property(lambda s: s.size[0], lambda s, v: setattr(s, "size", (v, s.size[1])))
    height = property(lambda s: s.size[1], lambda s, v: setattr(s, "size", (s.size[0], v)))
    center_x = property(lambda s: s.pos[0] + s.size[0] / 2)
    center_y = property(lambda s: s.pos[1] + s.size[1] / 2)
    center = property(lambda s: (s.center_x, s.center_y))
    def add_widget(self, w, index=0, canvas=None):
        self.children.insert(0, w); self.canvas.add(w.canvas); w.parent = self
    def remove_widget(self, w):
        if w in self.children:
            self.children.remove(w); self.canvas.remove(w.canvas); w.parent = None
    def clear_widgets(self):
        for c in self.children[:]: self.remove_widget(c)
    def bind(self, **kw):
        for k, v in kw.items(): self._bound.setdefault(k, []).append(v)
    def unbind(self, **kw): pass
    def fbind(self, *a, **k): pass
    def collide_point(self, x, y):
        return self.x <= x <= self.x + self.width and self.y <= y <= self.y + self.height
    def on_touch_down(self, t): return False
    def dispatch(self, *a, **k): pass
class Label(Widget):
    def __init__(self, **kw):
        self.text = ""; self.font_size = 14; self.color = (1, 1, 1, 1); self.texture_size = (0, 0)
        self.text_size = (None, None); self.halign = "left"; self.valign = "bottom"
        super().__init__(**kw)
class Button(Label):
    def __init__(self, **kw): super().__init__(**kw)
class Image(Widget): pass
class FloatLayout(Widget): pass
class BoxLayout(Widget): pass
class ModalView(Widget):
    def open(self, *a, **k): self.opened = True
    def dismiss(self, *a, **k): self.opened = False

class ScreenManager(Widget):
    def __init__(self, **kw):
        self._screens = {}; self._current = None; self.transition = None
        super().__init__(**kw)
    @property
    def screen_names(self): return list(self._screens)
    @property
    def screens(self): return list(self._screens.values())
    def add_widget(self, s, *a, **k):
        self._screens[s.name] = s; s.manager = self
        if self._current is None: self._current = s.name
    def has_screen(self, n): return n in self._screens
    def get_screen(self, n): return self._screens[n]
    @property
    def current(self): return self._current
    @current.setter
    def current(self, name):
        old = self._screens.get(self._current)
        new = self._screens[name]
        if old is not None and old is not new:
            old.dispatch_leave() if hasattr(old, "dispatch_leave") else None
        self._current = name
        if hasattr(new, "on_pre_enter"): new.on_pre_enter()
        if hasattr(new, "on_enter"): new.on_enter()
    @property
    def current_screen(self): return self._screens.get(self._current)
class Screen(FloatLayout):
    def __init__(self, **kw):
        self.name = ""; self.manager = None
        super().__init__(**kw)
        self.canvas.before.add(PushMatrix())   # RelativeLayout/Screen have these natively
        self.canvas.after.add(PopMatrix())
    def dispatch_leave(self):
        if hasattr(self, "on_leave"): self.on_leave()
class SlideTransition:
    def __init__(self, **k): self.__dict__.update(k)

# ---------- clock / animation ----------
class _Ev:
    def __init__(self, fn, t, repeat):
        self.fn, self.t, self.repeat, self.active = fn, t, repeat, True
    def cancel(self): self.active = False
    def __call__(self, *a): return self.fn(*a)
class _Clock:
    def __init__(self): self.events = []; self.now = 0.0
    def schedule_once(self, fn, t=0):
        e = _Ev(fn, self.now + t, False); self.events.append(e); return e
    def schedule_interval(self, fn, t):
        e = _Ev(fn, self.now + t, True); e.interval = t; self.events.append(e); return e
    def unschedule(self, x):
        for e in self.events:
            if e is x or e.fn == x: e.active = False
    def create_trigger(self, fn, *a, **k):
        return lambda *x: fn(0)
    def get_fps(self): return 60.0
    def get_boottime(self): return self.now
    def get_time(self): return self.now
    def advance(self, dt):
        self.now += dt
        for e in self.events[:]:
            if not e.active: continue
            if self.now >= e.t:
                e.fn(dt)
                if e.repeat: e.t = self.now + e.interval   # interval 0 = هر فریم
                else: e.active = False
        self.events = [e for e in self.events if e.active]
Clock = _Clock()
class Animation:
    started = []
    def __init__(self, **kw): self.kw = kw; self.repeat = False
    def __add__(self, o): return self
    def __and__(self, o): return self
    def start(self, w): Animation.started.append((w, self)); 
    def cancel(self, w): pass
    @staticmethod
    def cancel_all(w, *a): pass
    def bind(self, **k): pass

# ---------- misc ----------
class _Win:
    size = (1080, 1920); clearcolor = (0, 0, 0, 1); softinput_mode = ""
    def bind(self, **k): self.bound = k
    def __setattr__(self, k, v): object.__setattr__(self, k, v)
Window = _Win()
class App:
    _running_app = None
    def __init__(self, **kw):
        App._running_app = self; self.title = ""; self.root = None
        self.user_data_dir = os.environ.get("STUB_USER_DATA_DIR", "/tmp/stub_user_data")
    @classmethod
    def get_running_app(cls): return App._running_app
    def run(self): pass
    def stop(self): self.stopped = True
class MDApp(App):
    def __init__(self, **kw):
        super().__init__(**kw); self.theme_cls = MagicMock()
class Vector:
    def __init__(self, x=0.0, y=0.0):
        if y == 0.0 and isinstance(x, (tuple, list)): x, y = x
        self.x, self.y = float(x), float(y)
    def __getitem__(self, i): return (self.x, self.y)[i]
    def __iter__(self): return iter((self.x, self.y))
    def __len__(self): return 2
    def __add__(self, o): o = Vector(o) if not isinstance(o, Vector) else o; return Vector(self.x + o.x, self.y + o.y)
    def __sub__(self, o): o = Vector(o) if not isinstance(o, Vector) else o; return Vector(self.x - o.x, self.y - o.y)
    def __mul__(self, k): return Vector(self.x * k, self.y * k) if not isinstance(k, Vector) else Vector(self.x * k.x, self.y * k.y)
    __rmul__ = __mul__
    def __iadd__(self, o): r = self + o; self.x, self.y = r.x, r.y; return self
    def length(self): return (self.x ** 2 + self.y ** 2) ** 0.5
    def __repr__(self): return f"V({self.x},{self.y})"
class _Sound:
    def __init__(self): self.state = "stop"; self.volume = 1.0; self.loop = False
    def play(self): self.state = "play"
    def stop(self): self.state = "stop"
    def seek(self, *a): pass
class SoundLoader:
    @staticmethod
    def load(path): return _Sound()
class LabelBase:
    registered = []
    @staticmethod
    def register(**k): LabelBase.registered.append(k)
class Builder:
    @staticmethod
    def load_string(s, *a, **k): pass
class Config:
    @staticmethod
    def set(*a, **k): pass
class CoreImage:
    def __init__(self, *a, **k): self.texture = MagicMock()
class Atlas:
    def __init__(self, *a, **k): self.textures = {}
def dp(v): return v
def sp(v): return v
def _prop(default=None, **k): return default
NumericProperty = ObjectProperty = _prop

class _UI(Widget):
    """Permissive stand-in for KivyMD widgets (menu/shop/settings only)."""
    def __getattr__(self, n):
        if n.startswith("__"): raise AttributeError(n)
        return MagicMock()
    def open(self, *a, **k): pass
    def dismiss(self, *a, **k): pass
    def update_font_style(self, *a, **k): pass

def install():
    def mod(name, **attrs):
        m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
    mod("kivy"); mod("kivy.uix"); mod("kivymd"); mod("kivymd.uix"); mod("kivy.core"); mod("kivy.core.audio", SoundLoader=SoundLoader)
    mod("kivy.animation", Animation=Animation); mod("kivy.app", App=App); mod("kivy.atlas", Atlas=Atlas)
    mod("kivy.clock", Clock=Clock); mod("kivy.config", Config=Config)
    mod("kivy.core.image", Image=CoreImage); mod("kivy.core.text", LabelBase=LabelBase)
    mod("kivy.core.window", Window=Window)
    mod("kivy.graphics", Color=Color, Ellipse=Ellipse, InstructionGroup=InstructionGroup, Line=Line,
        PopMatrix=PopMatrix, PushMatrix=PushMatrix, Rectangle=Rectangle, Rotate=Rotate, Triangle=Triangle,
        Translate=Translate, RoundedRectangle=RoundedRectangle, Canvas=Canvas)
    mod("kivy.lang", Builder=Builder); mod("kivy.metrics", dp=dp, sp=sp)
    mod("kivy.properties", NumericProperty=NumericProperty, ObjectProperty=ObjectProperty)
    mod("kivy.uix.boxlayout", BoxLayout=BoxLayout); mod("kivy.uix.button", Button=Button)
    mod("kivy.uix.floatlayout", FloatLayout=FloatLayout); mod("kivy.uix.image", Image=Image)
    mod("kivy.uix.label", Label=Label); mod("kivy.uix.modalview", ModalView=ModalView)
    mod("kivy.uix.screenmanager", Screen=Screen, ScreenManager=ScreenManager, SlideTransition=SlideTransition)
    mod("kivy.uix.widget", Widget=Widget); mod("kivy.utils", platform="linux"); mod("kivy.vector", Vector=Vector)
    mod("kivymd.app", MDApp=MDApp)
    for sub, names in {"boxlayout": ["MDBoxLayout"], "button": ["MDFlatButton", "MDIconButton", "MDRaisedButton"],
                       "card": ["MDCard"], "dialog": ["MDDialog"], "floatlayout": ["MDFloatLayout"],
                       "label": ["MDIcon", "MDLabel"], "list": ["MDList"], "scrollview": ["MDScrollView"],
                       "selectioncontrol": ["MDSwitch"], "tab": ["MDTabs", "MDTabsBase"]}.items():
        mod(f"kivymd.uix.{sub}", **{n: type(n, (_UI,), {}) for n in names})
    mod("kivymd.uix.label.label", MDLabel=sys.modules["kivymd.uix.label"].MDLabel)

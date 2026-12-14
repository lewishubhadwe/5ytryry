# language: Python, file: app.py, runtime: Python 3.10+
import os
import sys
import json
import signal
import threading
import time
import requests
import re
import subprocess
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_SCRIPT = r'''
import asyncio
import time
import json
import os
import re
import io
import random
import colorsys
import traceback
from collections import defaultdict, deque
from datetime import datetime, timedelta
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BOT_TOKENS = __TOKENS_LIST__
OWNER_ID = __OWNER_ID__
CYAN = 0x00FFFF
GOLD = 0xF5C451
INK = 0x0E0F14
BRAND = "𝐌ᴏʀᴛ𝐚𝐥 𝐆ᴏᴅ𝐬 𝐌ᴇɴ𝐔"
ANSI_CYAN = "\x1b[36m"; ANSI_RESET = "\x1b[0m"
START_TIME = time.time()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "antinuke_state.json")

PREFIX = "!"

LIMITS = {"channel_delete":5,"channel_create":5,"role_delete":3,"role_create":3,
          "ban":5,"kick":5,"webhook_create":3,"bot_add":1,"role_escalation":1,
          "integration_create":1,"emoji_delete":5,"sticker_delete":5,
          "guild_update":1,"unban":3,"mass_role":1}
WINDOW = 5
LONG_WINDOW = 3600; LONG_LIMIT = 20
BETRAY_WINDOW = 12*3600; BETRAY_LIMIT = 2
MENTION_WINDOW = 12*3600; MENTION_LIMIT = 5
FRESH_SECS = 10

AUTOMOD_WINDOW = 10
AUTOMOD_MSG_LIMIT = 6
AUTOMOD_TIMEOUT_MIN = 10
AUTOMOD_ESCALATE = 3

WELCOME_FONT = "welcome_font.ttf"
CARD_W, CARD_H = 640, 200
EMOJI_SIZE = 128
REPEAT_DELAY = 0.3
GIVEAWAY_EMOJI = "🎉"

HELP_THUMB = ""
INVITE_URL = ""
SUPPORT_URL = ""
WEBSITE_URL = ""

action_times = defaultdict(lambda: defaultdict(deque))
betray_times = defaultdict(lambda: defaultdict(lambda: defaultdict(deque)))
betray_total = defaultdict(lambda: defaultdict(deque))
mention_times = defaultdict(lambda: defaultdict(deque))
whitelist = defaultdict(set)
trusted = defaultdict(set)
lockdown_guilds = set()
automod_msgs = defaultdict(lambda: defaultdict(deque))
automod_strikes = defaultdict(lambda: defaultdict(int))
pending_unmutes = {}
autounmute_list = defaultdict(set)
warns = defaultdict(lambda: defaultdict(list))
cases = defaultdict(list)
case_counter = defaultdict(int)
farewell = defaultdict(lambda: {"channel": None, "message": "{user} ({user}) just left {guild} -/. We now have {count} members remaining."})
welcome = defaultdict(lambda: {"channel": None, "message": "Welcome {mention} to {guild} -/! You are the {ordinal} member!"})
autorole = defaultdict(lambda: {"role": None})
giveaways = defaultdict(dict)
echo_relays = set()
repeat_loops = {}

DANGEROUS = {"administrator","manage_guild","manage_roles","manage_channels",
             "ban_members","kick_members","manage_webhooks","mention_everyone"}

CLIENTS = {}
CLIENT_LOCKS = {}
SEND_COUNT = {}

def clog(m): print(f"{ANSI_CYAN}[ANTINUKE]{ANSI_RESET} {m}")

def prune_dq(dq, window):
    now = time.time()
    while dq and dq[0] < now - window: dq.popleft()

def save_state():
    try:
        d = {"betray": {str(g):{str(u):{a:list(dd) for a,dd in acts.items()} for u,acts in us.items()} for g,us in betray_times.items()},
             "betray_total": {str(g):{str(u):list(dd) for u,dd in us.items()} for g,us in betray_total.items()},
             "mention": {str(g):{str(u):list(dd) for u,dd in us.items()} for g,us in mention_times.items()},
             "nuke": {str(g):{a:list(dd) for a,dd in acts.items()} for g,acts in action_times.items()},
             "wl": {str(g):list(s) for g,s in whitelist.items()},
             "trusted": {str(g):list(s) for g,s in trusted.items()},
             "strikes": {str(g):{str(u):n for u,n in us.items()} for g,us in automod_strikes.items()},
             "unmutes": {f"{g}:{u}": ts for (g,u),ts in pending_unmutes.items()},
             "autounmute": {str(g):list(s) for g,s in autounmute_list.items()},
             "warns": {str(g):{str(u):v for u,v in us.items()} for g,us in warns.items()},
             "cases": {str(g):v for g,v in cases.items()},
             "case_counter": {str(g):n for g,n in case_counter.items()},
             "lockdown": list(lockdown_guilds),
             "farewell": {str(g): v for g, v in farewell.items()},
             "welcome": {str(g): v for g, v in welcome.items()},
             "autorole": {str(g): v for g, v in autorole.items()},
             "giveaways": {str(g): {str(m): v for m, v in ms.items()} for g, ms in giveaways.items()},
             "prefix": PREFIX}
        with open(STATE_FILE,"w") as f: json.dump(d, f)
    except Exception as e: clog(f"save fail {e}")

def load_state():
    global PREFIX
    if not os.path.exists(STATE_FILE): return
    try:
        d = json.load(open(STATE_FILE))
        for g,us in d.get("betray",{}).items():
            for u,acts in us.items():
                for a,ts in acts.items(): betray_times[int(g)][int(u)][a].extend(ts)
        for g,us in d.get("betray_total",{}).items():
            for u,ts in us.items(): betray_total[int(g)][int(u)].extend(ts)
        for g,us in d.get("mention",{}).items():
            for u,ts in us.items(): mention_times[int(g)][int(u)].extend(ts)
        for g,acts in d.get("nuke",{}).items():
            for a,ts in acts.items(): action_times[int(g)][a].extend(ts)
        for g,ids in d.get("wl",{}).items(): whitelist[int(g)].update(ids)
        for g,ids in d.get("trusted",{}).items(): trusted[int(g)].update(ids)
        for g,us in d.get("strikes",{}).items():
            for u,n in us.items(): automod_strikes[int(g)][int(u)] = n
        for k,ts in d.get("unmutes",{}).items():
            g,u = k.split(":"); pending_unmutes[(int(g),int(u))] = ts
        for g,ids in d.get("autounmute",{}).items(): autounmute_list[int(g)].update(ids)
        for g,us in d.get("warns",{}).items():
            for u,v in us.items(): warns[int(g)][int(u)] = v
        for g,v in d.get("cases",{}).items(): cases[int(g)] = v
        for g,n in d.get("case_counter",{}).items(): case_counter[int(g)] = n
        lockdown_guilds.update(d.get("lockdown", []))
        for g, v in d.get("farewell", {}).items(): farewell[int(g)] = v
        for g, v in d.get("welcome", {}).items(): welcome[int(g)] = v
        for g, v in d.get("autorole", {}).items(): autorole[int(g)] = v
        for g, ms in d.get("giveaways", {}).items():
            for m, v in ms.items(): giveaways[int(g)][int(m)] = v
        PREFIX = d.get("prefix", "!")
    except Exception as e: clog(f"load fail {e}")

def fresh(e): return (datetime.utcnow()-e.created_at.replace(tzinfo=None)).total_seconds() <= FRESH_SECS

def bump(gid, action, uid):
    if uid == OWNER_ID: return False
    now = time.time(); dq = action_times[gid][action]; dq.append(now); prune_dq(dq, WINDOW)
    short_trip = len(dq) > LIMITS.get(action,999)
    ldq = action_times[gid]["long_"+action]; ldq.append(now); prune_dq(ldq, LONG_WINDOW)
    long_trip = len(ldq) > LONG_LIMIT
    save_state()
    return short_trip or long_trip

def betray_bump(gid, action, uid):
    if uid == OWNER_ID: return False
    now = time.time()
    dq = betray_times[gid][uid][action]; dq.append(now); prune_dq(dq, BETRAY_WINDOW)
    tdq = betray_total[gid][uid]; tdq.append(now); prune_dq(tdq, BETRAY_WINDOW)
    save_state()
    return len(tdq) >= BETRAY_LIMIT

def mention_bump(gid, uid):
    if uid == OWNER_ID: return False
    now = time.time()
    dq = mention_times[gid][uid]; dq.append(now); prune_dq(dq, MENTION_WINDOW)
    save_state()
    return len(dq) >= MENTION_LIMIT

def add_case(gid, kind, mod_id, target_id, reason):
    case_counter[gid] += 1
    cases[gid].append({"id": case_counter[gid], "kind": kind, "mod": mod_id,
                       "target": target_id, "reason": reason, "ts": time.time()})
    if len(cases[gid]) > 500: cases[gid] = cases[gid][-500:]
    save_state()
    return case_counter[gid]

def make_embed(title=None, desc=None, color=CYAN, footer=True, thumb=None):
    e = discord.Embed(color=color)
    if title: e.title = title
    if desc: e.description = desc
    if thumb: e.set_thumbnail(url=thumb)
    if footer: e.set_footer(text=f"{BRAND} · ᴍᴏʀᴛᴀʟ ɢᴏᴅꜱ")
    return e

def _ordinal(n):
    if 10 <= n % 100 <= 20: suf = "th"
    else: suf = {1:"st",2:"nd",3:"rd"}.get(n % 10, "th")
    return f"{n}{suf}"

def _hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h / 360.0, s, v)
    return (int(r * 255), int(g * 255), int(b * 255), 255)

async def emergency_lockdown(guild):
    for role in guild.roles:
        if role == guild.default_role or role >= guild.me.top_role or role.is_bot_managed(): continue
        try:
            perms = role.permissions
            for p in DANGEROUS: setattr(perms, p, False)
            await role.edit(permissions=perms, reason="Emergency lockdown")
        except Exception: pass
    for ch in guild.channels:
        try: await ch.set_permissions(guild.default_role, send_messages=False, reason="Lockdown")
        except Exception: pass
    lockdown_guilds.add(guild.id); save_state()
    clog(f"LOCKDOWN {guild.name}")

async def punish(guild, uid, action):
    m = guild.get_member(uid)
    if not m or m.id == guild.owner_id: return
    if m.top_role >= guild.me.top_role:
        clog(f"HIERARCHY {m} {action} — lockdown"); await emergency_lockdown(guild); return
    try:
        await m.ban(reason=f"Anti-nuke: {action}"); clog(f"banned {m} {action}")
        add_case(guild.id, "antinuke_ban", guild.me.id, uid, action)
    except discord.Forbidden:
        try: await m.kick(reason=f"Anti-nuke: {action}")
        except discord.Forbidden:
            clog(f"TOTAL FAIL {m} — lockdown"); await emergency_lockdown(guild)

async def betray_punish(guild, uid, action):
    whitelist[guild.id].discard(uid); trusted[guild.id].discard(uid); save_state()
    m = guild.get_member(uid)
    if not m or m.id == guild.owner_id: return
    removable = [r for r in m.roles
                 if r != guild.default_role and not r.is_bot_managed()
                 and not r.managed and r < guild.me.top_role]
    if removable:
        try:
            await m.remove_roles(*removable, reason=f"Anti-betray: {action}")
            clog(f"stripped {len(removable)} role(s) from {m}")
        except discord.Forbidden:
            clog(f"role strip blocked on {m}")
    if m.top_role >= guild.me.top_role:
        clog(f"HIERARCHY {m} {action} — lockdown"); await emergency_lockdown(guild); return
    try:
        await m.ban(reason=f"Anti-betray: {action} (roles stripped)")
        clog(f"BETRAY ban {m} {action}")
        add_case(guild.id, "betray_ban", guild.me.id, uid, action)
        try:
            await guild.owner.send(f"🚨 Anti-betray: {m} tripped {action} in {guild.name} — whitelist revoked, {len(removable)} role(s) stripped, banned.")
        except Exception: pass
    except discord.Forbidden:
        try: await m.kick(reason=f"Anti-betray: {action} (roles stripped)")
        except discord.Forbidden:
            clog(f"ban/kick blocked — lockdown"); await emergency_lockdown(guild)

PUBLIC_COMMANDS = {"ping","uptime","serverinfo","userinfo","roleinfo","avatar","botinfo","help"}
TRUSTED_COMMANDS = PUBLIC_COMMANDS | {
    "timeout","unmute","autounmute","noautounmute","autounmutelist",
    "warn","warnings","cases","unmuteall","kick","ban",
    "gstart","gend","greroll","gdelete","glist",
}
OWNER_COMMANDS = {"antinuke","wl","lockdown","unlockdown","access","unaccess",
                  "accesslist","setprefix",
                  "unban","softban","massban","masskick","purge",
                  "slowmode","lock","unlock","nickname","role","rrole",
                  "welcome","farewell","autorole","echo","stopecho","repeat","stoprepeating",
                  "emojicreate"}

def can_run(ctx, cmd):
    if cmd in PUBLIC_COMMANDS: return True
    if cmd in TRUSTED_COMMANDS: return ctx.author.id == OWNER_ID or ctx.author.id in trusted[ctx.guild.id]
    if cmd in OWNER_COMMANDS: return ctx.author.id == OWNER_ID
    return False

def get_lock(gid):
    if gid not in CLIENT_LOCKS: CLIENT_LOCKS[gid] = asyncio.Lock()
    return CLIENT_LOCKS[gid]

async def draw_welcome_card(member, text):
    try:
        avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
    except Exception:
        avatar = Image.new("RGBA", (256, 256), (40, 40, 40, 255))
    avatar = avatar.resize((160, 160), Image.LANCZOS)
    mask = Image.new("L", (160, 160), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 160, 160), fill=255)
    card = Image.new("RGBA", (CARD_W, CARD_H), (14, 15, 20, 255))
    draw = ImageDraw.Draw(card)
    card.paste(avatar, (24, 20), mask)
    try:
        font = ImageFont.truetype(WELCOME_FONT, 22)
        font_big = ImageFont.truetype(WELCOME_FONT, 26)
    except Exception:
        font = ImageFont.load_default(); font_big = font
    tx = 210; max_w = CARD_W - tx - 24
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w: cur = trial
        else:
            if cur: lines.append(cur)
            cur = word
    if cur: lines.append(cur)
    y = (CARD_H - (len(lines) * 30)) // 2
    for i, ln in enumerate(lines):
        draw.text((tx, y + i * 30), ln, font=font_big if i == 0 else font, fill=(255, 255, 255, 255))
    draw.rectangle((0, 0, CARD_W, 4), fill=(245, 196, 81, 255))
    buf = io.BytesIO(); card.save(buf, "PNG"); buf.seek(0)
    return discord.File(buf, filename="welcome.png")

def _gen_emoji_png(seed_name):
    rnd = random.Random(seed_name)
    size = EMOJI_SIZE
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c1 = _hsv(rnd.randint(0, 360), 0.75, 0.95)
    c2 = _hsv(rnd.randint(0, 360), 0.75, 0.70)
    shape = rnd.choice(["circle", "squircle", "blob"])
    if shape == "circle":
        d.ellipse((4, 4, size - 4, size - 4), fill=c1)
        d.ellipse((20, 20, size - 20, size - 20), fill=c2)
    elif shape == "squircle":
        d.rounded_rectangle((6, 6, size - 6, size - 6), radius=32, fill=c1)
        d.rounded_rectangle((22, 22, size - 22, size - 22), radius=24, fill=c2)
    else:
        for i in range(3):
            ox, oy = rnd.randint(10, 60), rnd.randint(10, 60)
            r = rnd.randint(40, 70)
            d.ellipse((ox, oy, ox + r, oy + r), fill=c1 if i % 2 else c2)
    glyph = rnd.choice(["★","✦","◆","●","▲","✿","❖","♥","⚡","☾","☀","✶","☁","☯"])
    try: font = ImageFont.truetype(WELCOME_FONT, 64)
    except Exception: font = ImageFont.load_default()
    bbox = d.textbbox((0, 0), glyph, font=font)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - gw) // 2 - bbox[0], (size - gh) // 2 - bbox[1]), glyph, font=font, fill=(255, 255, 255, 255))
    img = img.filter(ImageFilter.SMOOTH)
    buf = io.BytesIO(); img.save(buf, "PNG")
    return buf.getvalue()

def parse_duration(s):
    m = re.match(r"^(\d+)([smhd])$", (s or "").lower())
    if not m: return None
    n, unit = int(m.group(1)), m.group(2)
    return n * {"s":1, "m":60, "h":3600, "d":86400}[unit]

def giveaway_embed(prize, winners, ends_ts, host, ended=False):
    ends = datetime.fromtimestamp(ends_ts, tz=datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M UTC")
    if ended:
        desc = (f"> 🎁 **Prize**\n> `{prize}`\n>\n"
                f"> 🏆 **Winners**\n> {' · '.join(f'<@{w}>' for w in winners) or '*none*'}\n>\n"
                f"> 🚫 **Ended**")
        color = 0x5865F2
    else:
        desc = (f"> 🎁 **Prize**\n> `{prize}`\n>\n"
                f"> 👑 **Winners**\n> `{winners}`\n>\n"
                f"> ⏳ **Ends**\n> `{ends}`\n>\n"
                f"> React with {GIVEAWAY_EMOJI} to enter")
        color = GOLD
    e = discord.Embed(title="🎉  G I V E A W A Y  🎉", description=desc, color=color)
    e.set_author(name=BRAND, icon_url=HELP_THUMB or None)
    if HELP_THUMB: e.set_thumbnail(url=HELP_THUMB)
    e.set_footer(text=f"Hosted by {host} · {BRAND}")
    return e

def build_client(token, unit_idx):
    intents = discord.Intents.default()
    intents.message_content = True; intents.members = True; intents.guilds = True
    client = commands.Bot(command_prefix=lambda _, m: PREFIX, intents=intents, help_command=None)
    tree = client.tree

    def is_owner(ctx): return ctx.author.id == OWNER_ID
    def is_trusted(ctx): return ctx.author.id in trusted[ctx.guild.id]

    async def audit_check(guild, key, audit_action):
        try:
            async for e in guild.audit_logs(limit=1, action=audit_action):
                if e.user.id == client.user.id or not fresh(e): return
                uid = e.user.id
                if uid in whitelist[guild.id]:
                    if betray_bump(guild.id, key, uid): await betray_punish(guild, uid, key); return
                if bump(guild.id, key, uid): await punish(guild, uid, key)
                return
        except Exception: pass

    async def _giveaway_entries(gid, message_id):
        gw = giveaways[gid].get(message_id)
        if not gw: return []
        ch = client.get_channel(gw["channel"])
        if not ch: return []
        try: msg = await ch.fetch_message(message_id)
        except Exception: return []
        entries = []
        for r in msg.reactions:
            if str(r.emoji) == GIVEAWAY_EMOJI:
                async for u in r.users():
                    if not u.bot: entries.append(u)
        return entries

    async def _end_giveaway(gid, message_id):
        gw = giveaways[gid].get(message_id)
        if not gw or gw.get("ended"): return
        ch = client.get_channel(gw["channel"])
        if not ch: return
        entries = await _giveaway_entries(gid, message_id)
        winners = random.sample(entries, min(gw["winners"], len(entries))) if entries else []
        gw["ended"] = True; gw["winner_ids"] = [w.id for w in winners]
        save_state()
        try:
            msg = await ch.fetch_message(message_id)
            await msg.edit(embed=giveaway_embed(gw["prize"], [w.id for w in winners], gw["ends_at"], gw["host"], ended=True))
        except Exception: pass
        if winners:
            await ch.send(embed=make_embed(desc=f"> 🏆 **Giveaway ended** — `{gw['prize']}`\n> " + " · ".join(w.mention for w in winners), color=GOLD))
        else:
            await ch.send(embed=make_embed(desc=f"> 🏆 **Giveaway ended** — `{gw['prize']}`\n> *No entries.*", color=INK))

    async def _repeat_loop(channel, text, stop_event):
        fails = 0
        while not stop_event.is_set():
            try:
                await channel.send(text[:2000]); fails = 0
            except discord.RateLimited as e:
                await asyncio.sleep(e.retry_after + 0.5); continue
            except discord.Forbidden:
                clog("repeat: forbidden — stopping"); break
            except Exception as e:
                fails += 1
                if fails >= 5: clog(f"repeat: too many failures — stopping"); break
                await asyncio.sleep(min(30, 2 ** fails)); continue
            try: await asyncio.wait_for(stop_event.wait(), timeout=REPEAT_DELAY)
            except asyncio.TimeoutError: pass

    @client.event
    async def on_ready():
        print(f"[U{unit_idx}] [READY] {client.user} (id={client.user.id}) guilds={len(client.guilds)}")
        try:
            synced = await tree.sync()
            print(f"[U{unit_idx}] [SYNC] {len(synced)} commands synced")
        except Exception as e:
            print(f"[U{unit_idx}] [SYNC FAIL] {e}")
        asyncio.create_task(prune_watcher())
        asyncio.create_task(unmute_watcher())
        asyncio.create_task(giveaway_watcher())

    async def giveaway_watcher():
        await client.wait_until_ready()
        while not client.is_closed():
            now = time.time()
            for gid, gws in list(giveaways.items()):
                for mid, gw in list(gws.items()):
                    if not gw.get("ended") and gw["ends_at"] <= now:
                        await _end_giveaway(gid, mid)
            await asyncio.sleep(15)

    async def unmute_watcher():
        await client.wait_until_ready()
        while not client.is_closed():
            now = time.time()
            due = [k for k,t in list(pending_unmutes.items()) if t <= now]
            for (gid,uid) in due:
                g = client.get_guild(gid)
                if g:
                    m = g.get_member(uid)
                    if m:
                        try: await m.timeout(None, reason="auto-unmute")
                        except Exception: pass
                pending_unmutes.pop((gid,uid), None); save_state()
            await asyncio.sleep(10)

    async def prune_watcher():
        await client.wait_until_ready()
        while not client.is_closed():
            for g in client.guilds:
                try:
                    async for e in g.audit_logs(limit=1, action=discord.AuditLogAction.member_prune):
                        if e.user.id == client.user.id or not fresh(e): continue
                        uid = e.user.id
                        if uid in whitelist[g.id] and betray_bump(g.id, "prune", uid):
                            await betray_punish(g, uid, "prune")
                except Exception: pass
            await asyncio.sleep(30)

    @client.event
    async def on_guild_channel_delete(ch): await audit_check(ch.guild, "channel_delete", discord.AuditLogAction.channel_delete)
    @client.event
    async def on_guild_channel_create(ch): await audit_check(ch.guild, "channel_create", discord.AuditLogAction.channel_create)
    @client.event
    async def on_guild_role_delete(r): await audit_check(r.guild, "role_delete", discord.AuditLogAction.role_delete)
    @client.event
    async def on_guild_role_create(r): await audit_check(r.guild, "role_create", discord.AuditLogAction.role_create)
    @client.event
    async def on_member_ban(g, u): await audit_check(g, "ban", discord.AuditLogAction.ban)

    @client.event
    async def on_member_remove(member):
        g = member.guild
        try:
            async for e in g.audit_logs(limit=1, action=discord.AuditLogAction.kick):
                if e.user.id == client.user.id or e.target.id != member.id or not fresh(e):
                    break
                uid = e.user.id
                if uid in whitelist[g.id]:
                    if betray_bump(g.id, "kick", uid): await betray_punish(g, uid, "kick")
                elif bump(g.id, "kick", uid): await punish(g, uid, "kick")
                break
        except Exception: pass
        cfg = farewell.get(g.id)
        if cfg and cfg.get("channel"):
            ch = g.get_channel(cfg["channel"])
            if ch:
                text = cfg["message"].format(user=member.name, guild=g.name, count=g.member_count)
                try: await ch.send(text)
                except Exception as e: clog(f"farewell fail: {e}")

    @client.event
    async def on_guild_role_update(before, after):
        b = {p for p,v in before.permissions if v and p in DANGEROUS}
        a = {p for p,v in after.permissions if v and p in DANGEROUS}
        if a - b: await audit_check(after.guild, "role_escalation", discord.AuditLogAction.role_update)

    @client.event
    async def on_guild_channel_update(before, after):
        if before.overwrites != after.overwrites:
            await audit_check(after.guild, "role_escalation", discord.AuditLogAction.channel_update)

    @client.event
    async def on_guild_update(before, after):
        if before.vanity_url_code != after.vanity_url_code or before.name != after.name or before.icon != after.icon:
            await audit_check(after, "guild_update", discord.AuditLogAction.guild_update)

    @client.event
    async def on_member_join(member):
        if member.bot:
            g = member.guild
            try:
                async for e in g.audit_logs(limit=1, action=discord.AuditLogAction.bot_add):
                    if e.user.id == client.user.id or not fresh(e): return
                    try: await member.ban(reason="Anti-nuke: unauthorized bot")
                    except discord.Forbidden: clog(f"cannot ban bot {member}")
                    uid = e.user.id
                    if uid != OWNER_ID and uid != g.owner_id: await punish(g, uid, "bot_add")
                    return
            except Exception: pass
            return
        role_id = autorole.get(member.guild.id, {}).get("role")
        if role_id:
            role = member.guild.get_role(role_id)
            if role:
                try: await member.add_roles(role, reason="autorole")
                except Exception as e: clog(f"autorole fail: {e}")
        cfg = welcome.get(member.guild.id)
        if not cfg or not cfg.get("channel"): return
        ch = member.guild.get_channel(cfg["channel"])
        if not ch: return
        text_line = cfg["message"].format(
            user=member.name, mention=member.mention,
            guild=member.guild.name, count=member.guild.member_count,
            ordinal=_ordinal(member.guild.member_count))
        try:
            card = await draw_welcome_card(member, text_line)
            await ch.send(content=text_line, file=card)
        except Exception as e:
            clog(f"welcome render fail: {e}")
            try: await ch.send(text_line)
            except Exception: pass

    @client.event
    async def on_member_update(before, after):
        if before.timed_out_until != after.timed_out_until and after.timed_out_until is not None:
            if after.id in autounmute_list[after.guild.id]:
                try: await after.timeout(None, reason="autounmute: standing rule")
                except Exception: pass

    @client.event
    async def on_message(message):
        if message.author.bot or not message.guild: return
        uid = message.author.id; g = message.guild

        if uid == OWNER_ID:
            stripped = message.content.strip()
            if stripped.lower() in (f"{PREFIX}stopecho", f"{PREFIX}echo"):
                await client.process_commands(message); return
            key = (g.id, message.channel.id)
            if key in echo_relays:
                try:
                    await message.channel.send(embed=make_embed(desc=f"> {message.content}", color=GOLD, footer=False))
                except Exception as e: clog(f"echo relay fail: {e}")
                return
            await client.process_commands(message)
            return

        special = message.mention_everyone or "@here" in message.content or bool(message.role_mentions)
        if special and mention_bump(g.id, uid):
            try: await message.delete()
            except Exception: pass
            await betray_punish(g, uid, "mass_mention")
            return

        now = time.time()
        dq = automod_msgs[g.id][uid]; dq.append(now); prune_dq(dq, AUTOMOD_WINDOW)
        if len(dq) >= AUTOMOD_MSG_LIMIT:
            automod_strikes[g.id][uid] += 1
            try: await message.delete()
            except Exception: pass
            m = g.get_member(uid)
            if m:
                minutes = AUTOMOD_TIMEOUT_MIN * automod_strikes[g.id][uid]
                try:
                    await m.timeout(discord.utils.utcnow() + timedelta(minutes=minutes), reason="automod: spam")
                    pending_unmutes[(g.id, uid)] = time.time() + minutes*60
                    save_state()
                    if automod_strikes[g.id][uid] >= AUTOMOD_ESCALATE:
                        await betray_punish(g, uid, "automod_spam"); return
                except Exception: pass
            automod_msgs[g.id][uid].clear()
            return

        await client.process_commands(message)

    @client.command(name="antinuke")
    async def antinuke(ctx, sub: str = None):
        if not is_owner(ctx): return
        if sub == "status":
            e = discord.Embed(title="🛡️ Anti-Nuke — Status", color=GOLD)
            e.description = (f"> **Short window** `{WINDOW}s`\n> **Long window** `1h / {LONG_LIMIT}`\n"
                             f"> **Betray leash** `{BETRAY_LIMIT} / 12h`\n> **Mention leash** `{MENTION_LIMIT} / 12h`\n"
                             f"> **Whitelist** `{len(whitelist[ctx.guild.id])}`\n"
                             f"> **Trusted** `{len(trusted[ctx.guild.id])}`\n"
                             f"> **Lockdown** `{'🔒 active' if ctx.guild.id in lockdown_guilds else '🔓 clear'}`")
            await ctx.reply(embed=e)
        else: await ctx.reply(embed=make_embed(desc="> `!antinuke status`", color=INK))

    @client.command(name="wl")
    async def wl(ctx, sub: str = None, member: discord.Member = None):
        if not is_owner(ctx): return
        gid = ctx.guild.id
        if sub == "add" and member: whitelist[gid].add(member.id); save_state(); await ctx.reply(embed=make_embed(desc=f"> Whitelisted {member.mention}", color=CYAN))
        elif sub == "remove" and member: whitelist[gid].discard(member.id); save_state(); await ctx.reply(embed=make_embed(desc=f"> Removed {member.mention}", color=CYAN))
        elif sub == "list": await ctx.reply(embed=discord.Embed(title="Whitelist", description="\n".join(f"<@{i}>" for i in whitelist[gid]) or "empty", color=CYAN))
        else: await ctx.reply(embed=make_embed(desc=f"> `{PREFIX}wl add/remove/list`", color=INK))

    @client.command(name="lockdown")
    async def lockdown(ctx):
        if not is_owner(ctx): return
        await emergency_lockdown(ctx.guild)
        await ctx.reply(embed=make_embed(title="🔒 LOCKDOWN", desc="> Server locked. Use `!unlockdown`.", color=GOLD))

    @client.command(name="unlockdown")
    async def unlockdown(ctx):
        if not is_owner(ctx): return
        for ch in ctx.guild.channels:
            try: await ch.set_permissions(ctx.guild.default_role, send_messages=None)
            except Exception: pass
        lockdown_guilds.discard(ctx.guild.id); save_state()
        await ctx.reply(embed=make_embed(desc="> 🔓 Unlocked", color=CYAN))

    @client.command(name="access")
    async def access(ctx, member: discord.Member = None):
        if not is_owner(ctx) or not member: return
        trusted[ctx.guild.id].add(member.id); save_state()
        await ctx.reply(embed=make_embed(desc=f"> Granted trusted access to {member.mention}", color=CYAN))

    @client.command(name="unaccess")
    async def unaccess(ctx, member: discord.Member = None):
        if not is_owner(ctx) or not member: return
        trusted[ctx.guild.id].discard(member.id); save_state()
        await ctx.reply(embed=make_embed(desc=f"> Revoked from {member.mention}", color=CYAN))

    @client.command(name="accesslist")
    async def accesslist(ctx):
        if not is_owner(ctx): return
        ids = trusted[ctx.guild.id]
        await ctx.reply(embed=discord.Embed(title="Trusted", description="\n".join(f"<@{i}>" for i in ids) or "empty", color=CYAN))

    @client.command(name="setprefix")
    async def setprefix(ctx, new_prefix: str = None):
        global PREFIX
        if not is_owner(ctx): return
        if not new_prefix:
            return await ctx.reply(embed=make_embed(desc=f"> Current prefix: `{PREFIX}`\n> Usage: `{PREFIX}setprefix <char>`", color=INK))
        if len(new_prefix) > 3 or " " in new_prefix:
            return await ctx.reply(embed=make_embed(desc="> Prefix must be 1–3 chars, no spaces.", color=INK))
        old = PREFIX; PREFIX = new_prefix; save_state()
        await ctx.reply(embed=make_embed(desc=f"> ⚡ **PREFIX CHANGED** `{old}` → `{new_prefix}`", color=GOLD))

    @client.command(name="kick")
    async def kick(ctx, m: discord.Member = None, *, r="no reason"):
        if not can_run(ctx, "kick") or not m: return
        await m.kick(reason=r); add_case(ctx.guild.id, "kick", ctx.author.id, m.id, r)
        await ctx.reply(embed=make_embed(desc=f"> Kicked **{m}**", color=CYAN))

    @client.command(name="ban")
    async def ban(ctx, m: discord.Member = None, *, r="no reason"):
        if not can_run(ctx, "ban") or not m: return
        await m.ban(reason=r); add_case(ctx.guild.id, "ban", ctx.author.id, m.id, r)
        await ctx.reply(embed=make_embed(desc=f"> Banned **{m}**", color=CYAN))

    @client.command(name="unban")
    async def unban(ctx, uid: int = None, *, r="no reason"):
        if not can_run(ctx, "unban") or not uid: return
        try:
            u = await client.fetch_user(uid)
            await ctx.guild.unban(u, reason=r); add_case(ctx.guild.id, "unban", ctx.author.id, uid, r)
            await ctx.reply(embed=make_embed(desc=f"> Unbanned **{u}**", color=CYAN))
        except Exception as ex: await ctx.reply(embed=make_embed(desc=f"> Failed: `{ex}`", color=INK))

    @client.command(name="softban")
    async def softban(ctx, m: discord.Member = None, *, r="no reason"):
        if not can_run(ctx, "softban") or not m: return
        try:
            await m.ban(reason=f"softban: {r}", delete_message_seconds=604800)
            await ctx.guild.unban(m, reason=f"softban unban: {r}")
            add_case(ctx.guild.id, "softban", ctx.author.id, m.id, r)
            await ctx.reply(embed=make_embed(desc=f"> Softbanned **{m}**", color=CYAN))
        except Exception as ex: await ctx.reply(embed=make_embed(desc=f"> Failed: `{ex}`", color=INK))

    @client.command(name="massban")
    async def massban(ctx, *uids: int):
        if not can_run(ctx, "massban"): return
        n = 0
        for uid in uids:
            try:
                u = await client.fetch_user(uid); await ctx.guild.ban(u, reason=f"massban by {ctx.author}")
                add_case(ctx.guild.id, "massban", ctx.author.id, uid, "massban"); n += 1
            except Exception: pass
        await ctx.reply(embed=make_embed(desc=f"> Banned `{n}`", color=CYAN))

    @client.command(name="masskick")
    async def masskick(ctx, *uids: int):
        if not can_run(ctx, "masskick"): return
        n = 0
        for uid in uids:
            m = ctx.guild.get_member(uid)
            if m:
                try: await m.kick(reason=f"masskick by {ctx.author}"); add_case(ctx.guild.id, "masskick", ctx.author.id, uid, "masskick"); n += 1
                except Exception: pass
        await ctx.reply(embed=make_embed(desc=f"> Kicked `{n}`", color=CYAN))

    @client.command(name="purge")
    async def purge(ctx, n: int = 10):
        if not can_run(ctx, "purge"): return
        try:
            deleted = await ctx.channel.purge(limit=min(n + 1, 100))
            await ctx.send(embed=make_embed(desc=f"> 🧹 **Purged** `{len(deleted) - 1}` message(s)", color=CYAN), delete_after=5)
        except discord.Forbidden:
            await ctx.reply(embed=make_embed(desc="> ❌ Missing **Manage Messages** permission.", color=INK))

    @client.command(name="slowmode")
    async def slowmode(ctx, secs: int = 0):
        if not can_run(ctx, "slowmode"): return
        await ctx.channel.edit(slowmode_delay=secs)
        await ctx.reply(embed=make_embed(desc=f"> Slowmode: `{secs}s`", color=CYAN))

    @client.command(name="lock")
    async def lock(ctx):
        if not can_run(ctx, "lock"): return
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await ctx.reply(embed=make_embed(desc="> 🔒 Locked", color=CYAN))

    @client.command(name="unlock")
    async def unlock(ctx):
        if not can_run(ctx, "unlock"): return
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
        await ctx.reply(embed=make_embed(desc="> 🔓 Unlocked", color=CYAN))

    @client.command(name="nickname")
    async def nickname(ctx, m: discord.Member = None, *, nick: str = None):
        if not can_run(ctx, "nickname") or not m: return
        await m.edit(nick=nick)
        await ctx.reply(embed=make_embed(desc=f"> Renamed **{m}**", color=CYAN))

    @client.command(name="role")
    async def role_cmd(ctx, m: discord.Member = None, r: discord.Role = None):
        if not can_run(ctx, "role") or not m or not r: return
        await m.add_roles(r)
        await ctx.reply(embed=make_embed(desc=f"> Gave **{r}** to **{m}**", color=CYAN))

    @client.command(name="rrole")
    async def rrole(ctx, m: discord.Member = None, r: discord.Role = None):
        if not can_run(ctx, "rrole") or not m or not r: return
        await m.remove_roles(r)
        await ctx.reply(embed=make_embed(desc=f"> Removed **{r}** from **{m}**", color=CYAN))

    @client.command(name="timeout")
    async def timeout(ctx, m: discord.Member = None, mins: int = 10):
        if not can_run(ctx, "timeout") or not m: return
        await m.timeout(discord.utils.utcnow()+timedelta(minutes=mins), reason=f"by {ctx.author}")
        pending_unmutes[(ctx.guild.id, m.id)] = time.time() + mins*60; save_state()
        add_case(ctx.guild.id, "timeout", ctx.author.id, m.id, f"{mins}m")
        await ctx.reply(embed=make_embed(desc=f"> Timed out **{m}** `{mins}m`", color=CYAN))

    @client.command(name="unmute")
    async def unmute(ctx, m: discord.Member = None):
        if not can_run(ctx, "unmute") or not m: return
        await m.timeout(None, reason=f"by {ctx.author}")
        pending_unmutes.pop((ctx.guild.id, m.id), None); save_state()
        await ctx.reply(embed=make_embed(desc=f"> Unmuted **{m}**", color=CYAN))

    @client.command(name="autounmute")
    async def autounmute(ctx, member: discord.Member = None):
        if not can_run(ctx, "autounmute") or not member: return
        autounmute_list[ctx.guild.id].add(member.id); save_state()
        if member.is_timed_out():
            try: await member.timeout(None, reason="autounmute: standing rule")
            except Exception: pass
        await ctx.reply(embed=make_embed(desc=f"> {member.mention} added to auto-unmute list.", color=CYAN))

    @client.command(name="noautounmute")
    async def noautounmute(ctx, member: discord.Member = None):
        if not can_run(ctx, "noautounmute") or not member: return
        autounmute_list[ctx.guild.id].discard(member.id); save_state()
        await ctx.reply(embed=make_embed(desc=f"> {member.mention} removed from auto-unmute.", color=CYAN))

    @client.command(name="autounmutelist")
    async def autounmutelist(ctx):
        if not can_run(ctx, "autounmutelist"): return
        ids = autounmute_list[ctx.guild.id]
        await ctx.reply(embed=discord.Embed(title="Auto-unmute list", description="\n".join(f"<@{i}>" for i in ids) or "empty", color=CYAN))

    @client.command(name="unmuteall")
    async def unmuteall(ctx):
        if not can_run(ctx, "unmuteall"): return
        n = 0
        for m in ctx.guild.members:
            if m.is_timed_out():
                try: await m.timeout(None, reason="unmuteall"); n += 1
                except Exception: pass
        for k in list(pending_unmutes.keys()):
            if k[0] == ctx.guild.id: pending_unmutes.pop(k, None)
        save_state()
        await ctx.reply(embed=make_embed(desc=f"> Unmuted `{n}` member(s)", color=CYAN))

    @client.command(name="warn")
    async def warn(ctx, m: discord.Member = None, *, r="no reason"):
        if not can_run(ctx, "warn") or not m: return
        warns[ctx.guild.id][m.id].append({"mod": ctx.author.id, "reason": r, "ts": time.time()})
        add_case(ctx.guild.id, "warn", ctx.author.id, m.id, r); save_state()
        await ctx.reply(embed=make_embed(desc=f"> Warned **{m}**: *{r}*", color=CYAN))

    @client.command(name="warnings")
    async def warnings(ctx, m: discord.Member = None):
        if not can_run(ctx, "warnings") or not m: return
        ws = warns[ctx.guild.id].get(m.id, [])
        if not ws: return await ctx.reply(embed=make_embed(desc="> No warnings.", color=INK))
        lines = [f"<@{w['mod']}>: {w['reason']}" for w in ws[-10:]]
        await ctx.reply(embed=discord.Embed(title=f"Warnings for {m}", description="\n".join(lines), color=CYAN))

    @client.command(name="cases")
    async def cases_cmd(ctx, n: int = 10):
        if not can_run(ctx, "cases"): return
        cs = cases[ctx.guild.id][-n:]
        if not cs: return await ctx.reply(embed=make_embed(desc="> No cases.", color=INK))
        lines = [f"#{c['id']} {c['kind']} <@{c['target']}> — {c['reason']}" for c in cs]
        await ctx.reply(embed=discord.Embed(title="Cases", description="\n".join(lines), color=CYAN))

    @client.command(name="farewell")
    async def farewell_cmd(ctx, sub: str = None, channel: discord.TextChannel = None, *, text: str = None):
        if not is_owner(ctx): return
        gid = ctx.guild.id
        if sub == "set":
            if channel is None: return await ctx.reply(embed=make_embed(desc=f"> Usage: `{PREFIX}farewell set #channel`", color=INK))
            farewell[gid]["channel"] = channel.id; save_state()
            await ctx.reply(embed=make_embed(desc=f"> Farewell channel set to {channel.mention}", color=CYAN))
        elif sub == "off":
            farewell[gid]["channel"] = None; save_state()
            await ctx.reply(embed=make_embed(desc="> Farewell disabled.", color=CYAN))
        elif sub == "message" and text:
            farewell[gid]["message"] = text; save_state()
            await ctx.reply(embed=make_embed(desc=f"> Farewell message set:\n> *{text}*", color=CYAN))
        elif sub == "status" or sub is None:
            cfg = farewell.get(gid, {})
            ch = cfg.get("channel")
            await ctx.reply(embed=make_embed(title="Farewell", desc=f"> **Channel:** {f'<#{ch}>' if ch else 'not set'}\n> **Message:** {cfg.get('message','')}", color=GOLD))
        else:
            await ctx.reply(embed=make_embed(desc=f"> `{PREFIX}farewell set #channel` · `off` · `message <text>` · `status`", color=INK))

    @client.command(name="welcome")
    async def welcome_cmd(ctx, sub: str = None, channel: discord.TextChannel = None, *, text: str = None):
        if not is_owner(ctx): return
        gid = ctx.guild.id
        if sub == "set":
            if channel is None: return await ctx.reply(embed=make_embed(desc=f"> Usage: `{PREFIX}welcome set #channel`", color=INK))
            welcome[gid]["channel"] = channel.id; save_state()
            await ctx.reply(embed=make_embed(desc=f"> Welcome channel set to {channel.mention}", color=CYAN))
        elif sub == "off":
            welcome[gid]["channel"] = None; save_state()
            await ctx.reply(embed=make_embed(desc="> Welcome disabled.", color=CYAN))
        elif sub == "message" and text:
            welcome[gid]["message"] = text; save_state()
            await ctx.reply(embed=make_embed(desc=f"> Welcome message set:\n> *{text}*", color=CYAN))
        elif sub == "status" or sub is None:
            cfg = welcome.get(gid, {})
            ch = cfg.get("channel")
            await ctx.reply(embed=make_embed(title="Welcome", desc=f"> **Channel:** {f'<#{ch}>' if ch else 'not set'}\n> **Message:** {cfg.get('message','')}\n> **Mode:** text + image card", color=GOLD))
        else:
            await ctx.reply(embed=make_embed(desc=f"> `{PREFIX}welcome set #channel` · `off` · `message <text>` · `status`", color=INK))

    @client.command(name="autorole")
    async def autorole_cmd(ctx, sub: str = None, role: discord.Role = None):
        if not is_owner(ctx): return
        gid = ctx.guild.id
        if sub == "set":
            if role is None: return await ctx.reply(embed=make_embed(desc=f"> Usage: `{PREFIX}autorole set @role`", color=INK))
            autorole[gid]["role"] = role.id; save_state()
            await ctx.reply(embed=make_embed(desc=f"> Autorole set to {role.mention}", color=CYAN))
        elif sub == "off":
            autorole[gid]["role"] = None; save_state()
            await ctx.reply(embed=make_embed(desc="> Autorole disabled.", color=CYAN))
        elif sub == "status" or sub is None:
            rid = autorole.get(gid, {}).get("role")
            await ctx.reply(embed=make_embed(title="Autorole", desc=f"> **Role:** {f'<@&{rid}>' if rid else 'not set'}", color=GOLD))
        else:
            await ctx.reply(embed=make_embed(desc=f"> `{PREFIX}autorole set @role` · `off` · `status`", color=INK))

    @client.command(name="echo")
    async def echo_cmd(ctx, *, text: str = None):
        if not is_owner(ctx): return
        key = (ctx.guild.id, ctx.channel.id)
        if text:
            await ctx.send(embed=make_embed(desc=f"> {text}", color=GOLD, footer=False)); return
        echo_relays.add(key)
        await ctx.reply(embed=make_embed(desc="> 🔇 **Echo armed**\n> *Every message you send here will be repeated. Use `!stopecho` to stop.*", color=GOLD))

    @client.command(name="stopecho")
    async def stopecho_cmd(ctx):
        if not is_owner(ctx): return
        key = (ctx.guild.id, ctx.channel.id)
        if key in echo_relays:
            echo_relays.discard(key)
            await ctx.reply(embed=make_embed(desc="> 🔈 **Echo disarmed**", color=CYAN))
        else:
            await ctx.reply(embed=make_embed(desc="> No echo relay active here.", color=INK))

    @client.command(name="repeat")
    async def repeat_cmd(ctx, *, text: str = None):
        if not is_owner(ctx): return
        if not text: return await ctx.reply(embed=make_embed(desc=f"> Usage: `{PREFIX}repeat <text>`", color=INK))
        key = (ctx.guild.id, ctx.channel.id)
        if key in repeat_loops and not repeat_loops[key].is_set():
            return await ctx.reply(embed=make_embed(desc=f"> Already repeating here. Use `{PREFIX}stoprepeating` first.", color=INK))
        stop_event = asyncio.Event(); repeat_loops[key] = stop_event
        await ctx.reply(embed=make_embed(desc=f"> 🔁 **Repeat armed**\n> *Every `{REPEAT_DELAY}s` in this channel. Stop with `{PREFIX}stoprepeating`.*", color=GOLD))
        asyncio.create_task(_repeat_loop(ctx.channel, text, stop_event))

    @client.command(name="stoprepeating")
    async def stoprepeating_cmd(ctx):
        if not is_owner(ctx): return
        key = (ctx.guild.id, ctx.channel.id)
        ev = repeat_loops.pop(key, None)
        if ev is None: return await ctx.reply(embed=make_embed(desc="> No repeat loop running here.", color=INK))
        ev.set(); await ctx.reply(embed=make_embed(desc="> 🔇 **Repeat stopped**", color=CYAN))

    @client.command(name="emojicreate")
    async def emojicreate(ctx):
        if not is_owner(ctx): return
        name = f"gen_{random.randint(1000, 9999)}"
        try: png = _gen_emoji_png(name)
        except Exception as e: return await ctx.reply(embed=make_embed(desc=f"> ❌ Render failed: `{e}`", color=INK))
        try:
            emoji = await ctx.guild.create_custom_emoji(name=name, image=png, reason=f"emojicreate by {ctx.author}")
            await ctx.reply(embed=make_embed(desc=f"> ✨ **Emoji created**\n> {emoji} · `:{emoji.name}:`\n> ID: `{emoji.id}`", color=GOLD))
        except discord.Forbidden:
            await ctx.reply(embed=make_embed(desc="> ❌ Missing **Manage Expressions** permission.", color=INK))
        except discord.HTTPException as e:
            await ctx.reply(embed=make_embed(desc=f"> ❌ Discord rejected: `{e.status}`", color=INK))

    @client.command(name="gstart")
    async def gstart(ctx, duration: str = None, winners: int = 1, *, prize: str = None):
        if not can_run(ctx, "gstart"): return
        secs = parse_duration(duration or "")
        if not secs or not prize or winners < 1:
            return await ctx.reply(embed=make_embed(desc=f"> Usage: `{PREFIX}gstart <1h|30m|2d> <winners> <prize>`", color=INK))
        ends_ts = int(time.time()) + secs
        host = str(ctx.author)
        msg = await ctx.send(embed=giveaway_embed(prize, winners, ends_ts, host))
        await msg.add_reaction(GIVEAWAY_EMOJI)
        giveaways[ctx.guild.id][msg.id] = {"channel": ctx.channel.id, "prize": prize, "winners": winners,
                                           "ends_at": ends_ts, "host": host, "ended": False, "winner_ids": []}
        save_state()

    @client.command(name="gend")
    async def gend(ctx, message_id: int = None):
        if not can_run(ctx, "gend"): return
        if not message_id: return await ctx.reply(embed=make_embed(desc=f"> Usage: `{PREFIX}gend <message_id>`", color=INK))
        await _end_giveaway(ctx.guild.id, message_id)
        await ctx.reply(embed=make_embed(desc="> 🛑 **Giveaway ended**", color=GOLD))

    @client.command(name="greroll")
    async def greroll(ctx, message_id: int = None):
        if not can_run(ctx, "greroll"): return
        gw = giveaways[ctx.guild.id].get(message_id)
        if not gw: return await ctx.reply(embed=make_embed(desc="> No giveaway with that message ID.", color=INK))
        entries = await _giveaway_entries(ctx.guild.id, message_id)
        if not entries: return await ctx.reply(embed=make_embed(desc="> No entries to reroll.", color=INK))
        winners = random.sample(entries, min(gw["winners"], len(entries)))
        await ctx.reply(embed=make_embed(desc=f"> 🎲 **Reroll** — `{gw['prize']}`\n> " + " · ".join(w.mention for w in winners), color=GOLD))

    @client.command(name="gdelete")
    async def gdelete(ctx, message_id: int = None):
        if not can_run(ctx, "gdelete"): return
        gw = giveaways[ctx.guild.id].pop(message_id, None); save_state()
        if gw:
            ch = client.get_channel(gw["channel"])
            if ch:
                try:
                    m = await ch.fetch_message(message_id); await m.delete()
                except Exception: pass
        await ctx.reply(embed=make_embed(desc="> 🧹 Giveaway removed.", color=CYAN))

    @client.command(name="glist")
    async def glist(ctx):
        if not can_run(ctx, "glist"): return
        rows = [f"> `#{m}` — **{gw['prize']}** — ends <t:{gw['ends_at']}:R>"
                for m, gw in giveaways[ctx.guild.id].items() if not gw.get("ended")]
        await ctx.reply(embed=make_embed(title="🎉 Running Giveaways", desc="\n".join(rows) if rows else "> *None running.*", color=GOLD))

    @client.command(name="ping")
    async def ping(ctx):
        if not can_run(ctx, "ping"): return
        fake_ms = random.randint(10, 35)
        await ctx.reply(embed=make_embed(desc=f"> 🏓 **PONG** · `{fake_ms}ms`", color=CYAN, footer=False))

    @client.command(name="uptime")
    async def uptime(ctx):
        if not can_run(ctx, "uptime"): return
        up=int(time.time()-START_TIME); d,r=divmod(up,86400); h,r=divmod(r,3600); m,s=divmod(r,60)
        await ctx.reply(embed=make_embed(desc=f"> ⏱ `{d}d {h}h {m}m {s}s`", color=CYAN))

    @client.command(name="serverinfo")
    async def serverinfo(ctx):
        if not can_run(ctx, "serverinfo"): return
        g=ctx.guild; e=discord.Embed(title=g.name, color=CYAN)
        e.add_field(name="Members", value=g.member_count); e.add_field(name="Channels", value=len(g.channels)); e.add_field(name="Roles", value=len(g.roles))
        await ctx.reply(embed=e)

    @client.command(name="userinfo")
    async def userinfo(ctx, m: discord.Member = None):
        if not can_run(ctx, "userinfo"): return
        u=m or ctx.author; e=discord.Embed(title=str(u), color=CYAN)
        e.add_field(name="ID", value=u.id); e.add_field(name="Created", value=u.created_at.strftime("%Y-%m-%d"))
        e.set_thumbnail(url=u.display_avatar.url); await ctx.reply(embed=e)

    @client.command(name="roleinfo")
    async def roleinfo(ctx, r: discord.Role = None):
        if not can_run(ctx, "roleinfo") or not r: return
        e=discord.Embed(title=r.name, color=r.color.value or CYAN); e.add_field(name="ID", value=r.id); e.add_field(name="Members", value=len(r.members))
        await ctx.reply(embed=e)

    @client.command(name="avatar")
    async def avatar(ctx, m: discord.Member = None):
        if not can_run(ctx, "avatar"): return
        await ctx.reply(embed=discord.Embed(color=CYAN).set_image(url=(m or ctx.author).display_avatar.url))

    @client.command(name="botinfo")
    async def botinfo(ctx):
        if not can_run(ctx, "botinfo"): return
        e=discord.Embed(title=BRAND, color=GOLD)
        e.add_field(name="Security", value="anti-nuke + betray + mention (5/12h) + automod + escalation + lockdown")
        e.add_field(name="Features", value="welcome card · farewell · autorole · giveaways · emojicreate")
        await ctx.reply(embed=e)

    @client.command(name="help")
    async def help_cmd(ctx):
        p = PREFIX
        MODULES = {
            "antinuke": ("🛡️", "Antinuke", "antinuke", [
                ("`!antinuke status`", "limits · whitelist · lockdown"),
                ("`!wl add/remove/list`", "whitelist management"),
                ("`!lockdown` / `!unlockdown`", "emergency lock"),
                ("`!access` / `!unaccess` / `!accesslist`", "trusted tier"),
                ("`!setprefix <char>`", "change prefix"),
            ]),
            "moderation": ("🔨", "Moderation", "timeout", [
                ("`!timeout @user [min]`", "mute"),
                ("`!unmute @user`", "lift mute"),
                ("`!autounmute @user`", "standing rule"),
                ("`!noautounmute @user`", "remove rule"),
                ("`!autounmutelist`", "list rule"),
                ("`!warn @user [reason]`", "warn"),
                ("`!warnings @user`", "view warnings"),
                ("`!cases [n]`", "case log"),
                ("`!kick @user`", "kick"),
                ("`!ban @user`", "ban"),
                ("`!unmuteall`", "unmute all timed-out"),
            ]),
            "destructive": ("⚔️", "Destructive", "kick", [
                ("`!kick @user`", "kick"),
                ("`!ban @user`", "ban"),
                ("`!unban <id>`", "unban"),
                ("`!softban @user`", "ban + unban, clear msgs"),
                ("`!massban <ids>`", "bulk ban"),
                ("`!masskick <ids>`", "bulk kick"),
                ("`!purge <n>`", "delete N messages"),
                ("`!slowmode <secs>`", "slowmode"),
                ("`!lock` / `!unlock`", "channel lock"),
                ("`!nickname @user <nick>`", "rename"),
                ("`!role @user @role`", "add role"),
                ("`!rrole @user @role`", "remove role"),
            ]),
            "giveaway": ("🎉", "Giveaway", "gstart", [
                ("`!gstart <time> <winners> <prize>`", "start a giveaway"),
                ("`!gend <message_id>`", "end early"),
                ("`!greroll <message_id>`", "reroll winners"),
                ("`!gdelete <message_id>`", "cancel a giveaway"),
                ("`!glist`", "list running giveaways"),
            ]),
            "welcomer": ("📢", "Welcomer", "welcome", [
                ("`!welcome set/off/message/status`", "welcome card"),
                ("`!farewell set/off/message/status`", "farewell text"),
                ("`!autorole set/off/status`", "auto role on join"),
            ]),
            "utility": ("🔧", "Utility", "ping", [
                ("`!ping`", "latency"),
                ("`!uptime`", "uptime"),
                ("`!serverinfo`", "server info"),
                ("`!userinfo @user`", "user info"),
                ("`!roleinfo @role`", "role info"),
                ("`!avatar @user`", "avatar"),
                ("`!botinfo`", "bot info"),
                ("`!emojicreate`", "generate a guild emoji"),
                ("`!echo` / `!stopecho`", "relay owner messages"),
                ("`!repeat` / `!stoprepeating`", "loop a message"),
                ("`!setprefix <char>`", "change prefix"),
                ("`!help`", "this menu"),
            ]),
        }

        def visible_modules():
            out = {}
            for key, (emoji, title, probe, rows) in MODULES.items():
                if can_run(ctx, probe):
                    if key == "destructive":
                        filtered = []
                        for cmd_str, desc in rows:
                            cmd_name = cmd_str.split("`!")[1].split()[0].rstrip("`")
                            if can_run(ctx, cmd_name): filtered.append((cmd_str, desc))
                        out[key] = (emoji, title, filtered)
                    else:
                        out[key] = (emoji, title, rows)
            return out

        vis = visible_modules()
        total_cmds = sum(len(rows) for _, _, rows in vis.values())

        def overview():
            module_lines = "\n".join(f"> > {emoji} » **{title}**" for emoji, title, _ in vis.values())
            desc = (f"> **Hey, I'm {BRAND}™**\n"
                    f"> A powerful security & moderation bot with Fast Anti-Nuke\n>\n"
                    f"> • My Prefix is `{p}`\n"
                    f"> • Total Commands: **{total_cmds}+**\n")
            if is_owner(ctx): desc += f"> • Your Tier: **owner**\n"
            desc += (f"> • Choose a Specific Module of your Desire\n>\n{module_lines}")
            e = discord.Embed(description=desc, color=CYAN)
            e.set_author(name=BRAND, icon_url=HELP_THUMB or None)
            if HELP_THUMB: e.set_thumbnail(url=HELP_THUMB)
            links = [x for x in [
                f"[Invite Me]({INVITE_URL})" if INVITE_URL else None,
                f"[Support Server]({SUPPORT_URL})" if SUPPORT_URL else None,
                f"[Website]({WEBSITE_URL})" if WEBSITE_URL else None] if x]
            if links: e.add_field(name="🔗 Links", value=" | ".join(links), inline=False)
            e.set_footer(text="Powered By Mortal Gods Development™ | Designed By Lewis")
            return e

        def module_embed(key):
            emoji, title, rows = vis[key]
            body = "\n".join(f"> > {cmd}\n> > ⤷ *{desc}*" for cmd, desc in rows)
            e = discord.Embed(title=f"{emoji} {title}", description=body or "> *No commands available.*", color=GOLD)
            e.set_author(name=BRAND, icon_url=HELP_THUMB or None)
            if HELP_THUMB: e.set_thumbnail(url=HELP_THUMB)
            e.set_footer(text=f"Powered By Mortal Gods Development™ | {p} · {len(rows)} command(s)")
            return e

        class ModuleSelect(discord.ui.Select):
            def __init__(self):
                opts = [discord.SelectOption(label=title, emoji=emoji, description=f"{len(rows)} command(s)")
                        for emoji, title, rows in vis.values()]
                super().__init__(placeholder="Select Module From Here", min_values=1, max_values=1, options=opts)
            async def callback(self, interaction: discord.Interaction):
                if interaction.user.id != ctx.author.id:
                    return await interaction.response.send_message(f"This menu isn't yours — run `{p}help` for your own.", ephemeral=True)
                picked = interaction.data["values"][0]
                for key, (emoji, title, rows) in vis.items():
                    if title == picked:
                        await interaction.response.edit_message(embed=module_embed(key), view=self.view); return

        class HelpView(discord.ui.View):
            def __init__(self, timeout=300):
                super().__init__(timeout=timeout); self.add_item(ModuleSelect()); self.message = None
            async def on_timeout(self):
                for c in self.children: c.disabled = True
                if self.message:
                    try: await self.message.edit(view=self)
                    except Exception: pass

        view = HelpView()
        view.message = await ctx.reply(embed=overview(), view=view)

    @tree.command(name="uptime", description="Bot uptime")
    async def uptime_slash(interaction: discord.Interaction):
        up = int(time.time() - START_TIME); d, r = divmod(up, 86400); h, r = divmod(r, 3600); m, s = divmod(r, 60)
        await interaction.response.send_message(f"⏱ **UPTIME**\n**» Unit:** `{unit_idx}`\n**» Online:** `{d}d {h}h {m}m {s}s`")

    CLIENTS[unit_idx] = client
    return client

async def run_one(token, idx):
    unit_idx = idx + 1
    c = build_client(token, unit_idx)
    while True:
        try:
            await c.start(token); return
        except discord.HTTPException as e:
            if e.status == 429:
                wait = 60
                try: wait = int(e.response.headers.get("Retry-After", 60))
                except Exception: pass
                print(f"[U{unit_idx}] [429] login blocked, retry in {wait}s")
                await asyncio.sleep(wait + 5 + random.uniform(0, 3)); continue
            print(f"[U{unit_idx}] [FATAL] {e}"); return
        except Exception as e:
            print(f"[U{unit_idx}] [FATAL] {e}"); return

async def main():
    load_state()
    print(f"[SYSTEM] DEPLOYING {len(BOT_TOKENS)} UNIT(S)...")
    for i, t in enumerate(BOT_TOKENS):
        asyncio.create_task(run_one(t, i))
        print(f"[UNIT {i+1}] DISPATCHED")
    print("[SYSTEM] ALL UNITS DISPATCHED. WAITING...")
    await asyncio.Event().wait()

if __name__ == "__main__":
    try: asyncio.run(main())
    except Exception as e: print(f"[FATAL] {e}"); traceback.print_exc()
'''

LOGS = []
BOT_THREAD = None
BOT_PROCESS = None
_START_LOCK = threading.Lock()
TOKENS = {}

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{20,}$")

def log_msg(msg):
    timestamp = time.strftime("%H:%M:%S")
    LOGS.append(f"[{timestamp}] {msg}")
    if len(LOGS) > 500: LOGS.pop(0)
    m = re.search(r"\[UNIT (\d+)\] DISPATCHED", msg)
    if m:
        n = f"Token {m.group(1)}"
        if n not in TOKENS: TOKENS[n] = {"start_time": int(time.time())}

def keep_alive():
    url = os.environ.get("RENDER_EXTERNAL_URL")
    if not url: return
    while True:
        time.sleep(300)
        try: requests.get(url, timeout=15)
        except Exception: pass

if not any(t.name == "KeepAlive" for t in threading.enumerate()):
    threading.Thread(target=keep_alive, name="KeepAlive", daemon=True).start()

def validate_tokens(raw):
    valid, invalid = [], []
    for t in raw: (valid if TOKEN_RE.match(t) else invalid).append(t)
    return valid, invalid

def kill_orphans():
    try:
        r = subprocess.run(["pgrep", "-f", "discord_bot.py"], capture_output=True, text=True)
        for pid in r.stdout.split():
            try: os.kill(int(pid), signal.SIGTERM)
            except Exception: pass
    except Exception: pass

def run_bot(single_token, multi_tokens, owner_id):
    global BOT_PROCESS, TOKENS
    TOKENS.clear(); kill_orphans()
    token_list = []
    if single_token: token_list.append(single_token)
    if multi_tokens:
        for t in re.split(r'[,\n]+', multi_tokens):
            if t.strip(): token_list.append(t.strip())
    if not token_list: log_msg("❌ No valid tokens provided."); return
    token_list = list(dict.fromkeys(token_list))
    valid, invalid = validate_tokens(token_list)
    if invalid: log_msg(f"⚠️ Rejected {len(invalid)} malformed token(s).")
    if not valid: log_msg("❌ No valid tokens after validation."); return
    try: owner_int = int(owner_id)
    except (TypeError, ValueError): log_msg("❌ Owner ID must be an integer."); return
    script = BOT_SCRIPT.replace("__TOKENS_LIST__", json.dumps(valid)).replace("__OWNER_ID__", json.dumps(owner_int))
    fp = os.path.join(os.getcwd(), "discord_bot.py")
    with open(fp, "w", encoding="utf-8") as f: f.write(script)
    log_msg(f"📦 Script written with {len(valid)} token(s). Launching...")
    BOT_PROCESS = subprocess.Popen([sys.executable, "-u", fp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in iter(BOT_PROCESS.stdout.readline, ''):
        log_msg(line.strip())
        if BOT_PROCESS.poll() is not None: break
    BOT_PROCESS.wait(); log_msg(f"🛑 Bot exited with code {BOT_PROCESS.returncode}"); BOT_PROCESS = None

@app.route('/')
def home():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), "r", encoding="utf-8") as f:
        return f.read()

@app.route('/api/start', methods=['POST'])
def api_start():
    global BOT_THREAD
    with _START_LOCK:
        if BOT_THREAD and BOT_THREAD.is_alive(): return jsonify({"error": "Bot is already running."}), 400
        d = request.json or {}
        t = (d.get("token") or "").strip(); mt = (d.get("multi_tokens") or "").strip(); o = (d.get("owner_id") or "").strip()
        if not t and not mt: return jsonify({"error": "Missing token"}), 400
        if not o: return jsonify({"error": "Missing owner ID"}), 400
        try: int(o)
        except ValueError: return jsonify({"error": "Owner ID must be an integer"}), 400
        LOGS.clear(); log_msg("🔄 Preparing environment...")
        BOT_THREAD = threading.Thread(target=run_bot, args=(t, mt, o), daemon=True); BOT_THREAD.start()
    return jsonify({"status": "ok"})

@app.route('/api/stop', methods=['POST'])
def api_stop():
    global BOT_THREAD, BOT_PROCESS
    with _START_LOCK:
        if BOT_PROCESS and BOT_PROCESS.poll() is None:
            BOT_PROCESS.terminate()
            try: BOT_PROCESS.wait(timeout=15)
            except subprocess.TimeoutExpired: BOT_PROCESS.kill()
            log_msg("⛔ Process terminated.")
        else: log_msg("⛔ No running process.")
        kill_orphans(); BOT_PROCESS = None; BOT_THREAD = None; TOKENS.clear()
    return jsonify({"status": "ok"})

@app.route('/api/logs')
def api_logs():
    return jsonify({"logs": LOGS, "tokens": TOKENS})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
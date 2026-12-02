# -*- coding: utf-8 -*-
"""
==============================================================================
 MESIN PENCATAT UANG - Personal Finance Tracker
==============================================================================
Versi 3.0 - transformasi total dari aplikasi Tkinter lama menjadi pencatat
keuangan pribadi. Seluruh aplikasi difokuskan pada pencatatan transaksi,
anggaran, jatah makan, statistik, dan pengelolaan data keuangan pribadi.

Fokus aplikasi:
- Dashboard keuangan pribadi
- Uang masuk dan uang keluar
- Jatah makan harian yang aman
- Anggaran bulanan dan dua-mingguan
- Quick Add makan pagi/siang/malam
- Riwayat transaksi dengan filter
- Statistik dan grafik
- Pengaturan nama, saldo awal, kategori, anggaran, dan ambang peringatan
- Backup, restore, import, export JSON/CSV
- Penyimpanan otomatis ke data_keuangan_kost.json
- Data awal aplikasi dibuat kosong agar pengguna dapat memulai pencatatan sendiri

Pintasan:
F1 Dashboard | F2 Uang Masuk | F3 Uang Keluar | F4 Jatah Makan
F5 Anggaran | F6 Statistik | F7 Riwayat | F8 Pengaturan
Ctrl+K Command Palette | Ctrl+N Transaksi baru | Ctrl+Shift+B Backup
Ctrl+R Refresh | F11 Layar penuh | Esc Keluar layar penuh
==============================================================================
"""
import csv
import datetime as dt
import json
import math
import os
import shutil
import statistics
import sys
import tempfile
import time
import uuid
from collections import defaultdict
from pathlib import Path

APP_NAME = "Mesin Pencatat Uang"
APP_VERSION = "3.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data_keuangan_kost.json")
BACKUP_DIR = os.path.join(BASE_DIR, "backup_keuangan")
EXPORT_DIR = os.path.join(BASE_DIR, "export_keuangan")
SCHEMA_VERSION = 4
# ==============================================================================
# TEMA
# ==============================================================================
class T:
    PRIMARY = "#2563EB"
    PRIMARY_DARK = "#1D4ED8"
    PRIMARY_SOFT = "#E8F0FF"
    SECONDARY = "#7C3AED"
    SECONDARY_SOFT = "#F0E9FF"
    SIDEBAR = "#172033"
    SIDEBAR_HOVER = "#24304A"
    SIDEBAR_TEXT = "#E7ECF5"
    SIDEBAR_MUTED = "#9AA7BC"
    BG = "#F5F7FB"
    CARD = "#FFFFFF"
    BORDER = "#E1E6EF"
    TEXT = "#18212F"
    MUTED = "#68758A"
    SUBTLE = "#9AA5B5"
    SUCCESS = "#16A36A"
    SUCCESS_SOFT = "#E6F7EF"
    DANGER = "#DC3545"
    DANGER_SOFT = "#FDECEF"
    WARN = "#D97706"
    WARN_SOFT = "#FFF3DE"
    INFO = "#0891B2"
    INFO_SOFT = "#E4F7FA"
    FOOD = "#EA580C"
    FOOD_SOFT = "#FFF0E8"
    FONT = "Segoe UI"
    EMOJI = "Segoe UI Emoji"
    MONO = "Consolas"
    SCALE = 1.0


def F(size=10, weight="normal"):
    return (T.FONT, size, weight)


def FE(size=18):
    return (T.EMOJI, size)


def init_theme(root):
    families = set(tkfont.families(root))
    for name in ("Segoe UI", "Inter", "Noto Sans", "Helvetica Neue", "Arial", "DejaVu Sans"):
        if name in families:
            T.FONT = name
            break
    for name in ("Segoe UI Emoji", "Noto Color Emoji", "Apple Color Emoji", T.FONT):
        if name in families:
            T.EMOJI = name
            break
    for name in ("Consolas", "Cascadia Mono", "DejaVu Sans Mono", "Courier New"):
        if name in families:
            T.MONO = name
            break
    try:
        T.SCALE = max(1.0, root.winfo_fpixels("1i") / 96.0)
    except Exception:
        T.SCALE = 1.0


def px(value):
    return int(round(value * T.SCALE))


def shade(color, amount):
    color = color.lstrip("#")
    if len(color) != 6:
        return "#000000"
    rgb = [int(color[i:i+2], 16) for i in (0, 2, 4)]
    rgb = [max(0, min(255, int(x + 255 * amount / 100))) for x in rgb]
    return "#%02x%02x%02x" % tuple(rgb)
# ==============================================================================
# FORMAT, TANGGAL, DAN VALIDASI
# ==============================================================================
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]


def rp(value):
    try:
        value = int(round(float(value)))
    except (TypeError, ValueError):
        value = 0
    sign = "-" if value < 0 else ""
    return (sign + "Rp " + f"{abs(value):,}").replace(",", ".")


def rp_short(value):
    value = float(value or 0)
    if abs(value) >= 1_000_000_000:
        return f"Rp {value / 1_000_000_000:.1f} M"
    if abs(value) >= 1_000_000:
        return f"Rp {value / 1_000_000:.1f} jt"
    if abs(value) >= 1_000:
        return f"Rp {value / 1_000:.0f} rb"
    return rp(value)


def parse_money(value):
    text = str(value or "").strip().lower().replace("rp", "").replace(" ", "")
    if not text:
        return 0
    text = text.replace(".", "").replace(",", "")
    digits = "".join(ch for ch in text if ch.isdigit() or ch == "-")
    try:
        return int(digits or 0)
    except ValueError:
        return 0


def parse_float(value, default=0.0):
    try:
        return float(str(value).replace(",", ".").strip())
    except (TypeError, ValueError):
        return default


def iso_today():
    return dt.date.today().isoformat()


def now_str():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_date(value):
    return dt.date.fromisoformat(str(value)[:10])


def date_label(value):
    try:
        d = parse_date(value)
        return f"{d.day} {BULAN[d.month - 1]} {d.year}"
    except Exception:
        return str(value)


def long_today():
    d = dt.date.today()
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


def month_key(value=None):
    if value is None:
        d = dt.date.today()
    elif isinstance(value, dt.datetime):
        d = value.date()
    elif isinstance(value, dt.date):
        d = value
    else:
        d = parse_date(value)
    return f"{d.year:04d}-{d.month:02d}"


def days_in_month(year, month):
    if month == 12:
        nxt = dt.date(year + 1, 1, 1)
    else:
        nxt = dt.date(year, month + 1, 1)
    return (nxt - dt.date(year, month, 1)).days


def month_start(value=None):
    d = dt.date.today() if value is None else parse_date(value)
    return d.replace(day=1)


def month_end(value=None):
    d = dt.date.today() if value is None else parse_date(value)
    return d.replace(day=days_in_month(d.year, d.month))


def clamp(value, low, high):
    return max(low, min(high, value))


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def uid(prefix="TRX"):
    return f"{prefix}-{dt.datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8].upper()}"


class ValidationError(ValueError):
    pass


class Validator:
    @staticmethod
    def required(value, label):
        text = str(value or "").strip()
        if not text:
            raise ValidationError(f"{label} wajib diisi.")
        return text

    @staticmethod
    def positive_money(value, label):
        amount = parse_money(value)
        if amount <= 0:
            raise ValidationError(f"{label} harus lebih dari Rp 0.")
        return amount

    @staticmethod
    def nonnegative_money(value, label):
        amount = parse_money(value)
        if amount < 0:
            raise ValidationError(f"{label} tidak boleh negatif.")
        return amount

    @staticmethod
    def date(value, label="Tanggal"):
        try:
            return dt.date.fromisoformat(str(value).strip())
        except ValueError as exc:
            raise ValidationError(f"{label} harus berformat YYYY-MM-DD.") from exc

    @staticmethod
    def choice(value, choices, label):
        if value not in choices:
            raise ValidationError(f"{label} tidak valid.")
        return value
# ==============================================================================
# DEFAULT CONFIGURATION
# ==============================================================================
DEFAULT_EXPENSE_CATEGORIES = [
    {"id": "makan", "name": "Makan & Minum", "icon": "Ã°Å¸ÂÅ¡", "period": "monthly", "budget": 1500000, "active": True},
    {"id": "bbm", "name": "BBM / Bensin", "icon": "Ã¢â€ºÂ½", "period": "biweekly", "budget": 300000, "active": True},
    {"id": "kuota", "name": "Kuota / Paket Data", "icon": "Ã°Å¸â€œÂ¶", "period": "biweekly", "budget": 150000, "active": True},
    {"id": "jajan", "name": "Jajan & Nongkrong", "icon": "Ã¢Ëœâ€¢", "period": "monthly", "budget": 300000, "active": True},
    {"id": "kuliah", "name": "Kebutuhan Kuliah", "icon": "Ã°Å¸â€œÅ¡", "period": "monthly", "budget": 200000, "active": True},
    {"id": "personal", "name": "Barang Personal", "icon": "Ã°Å¸Â§Â´", "period": "monthly", "budget": 150000, "active": True},
    {"id": "lainnya", "name": "Lainnya", "icon": "Ã°Å¸â€œÂ¦", "period": "monthly", "budget": 0, "active": True},
]

DEFAULT_INCOME_CATEGORIES = [
    {"id": "saku", "name": "Saku", "icon": "Ã°Å¸â€™Âµ", "active": True},
    {"id": "kiriman", "name": "Kiriman", "icon": "Ã°Å¸â€™Â¸", "active": True},
    {"id": "tambahan", "name": "Uang Tambahan", "icon": "Ã¢Å¾â€¢", "active": True},
    {"id": "beasiswa", "name": "Beasiswa", "icon": "Ã°Å¸Å½â€œ", "active": True},
    {"id": "lainnya_masuk", "name": "Lainnya", "icon": "Ã°Å¸â€™Â°", "active": True},
]

DEFAULT_ACCOUNTS = [
    {"id": "cash", "name": "Cash", "icon": "Ã°Å¸â€™Âµ", "type": "cash", "opening_balance": 0, "active": True},
    {"id": "dana", "name": "DANA", "icon": "Ã°Å¸â€™â„¢", "type": "ewallet", "opening_balance": 0, "active": True},
    {"id": "gopay", "name": "GoPay", "icon": "Ã°Å¸Å¸Â¢", "type": "ewallet", "opening_balance": 0, "active": True},
    {"id": "shopeepay", "name": "ShopeePay", "icon": "Ã°Å¸Å¸Â ", "type": "ewallet", "opening_balance": 0, "active": True},
    {"id": "bni", "name": "BNI", "icon": "Ã°Å¸ÂÂ¦", "type": "bank", "opening_balance": 0, "active": True},
    {"id": "lainnya_account", "name": "Lainnya", "icon": "Wallet", "type": "other", "opening_balance": 0, "active": True},
]

DEFAULT_SETTINGS = {
    "schema_version": SCHEMA_VERSION,
    "profile": {"name": ""},
    "opening_balance": 0,
    "accounts": DEFAULT_ACCOUNTS,
    "expense_categories": DEFAULT_EXPENSE_CATEGORIES,
    "income_categories": DEFAULT_INCOME_CATEGORIES,
    "quick_meals": {"Pagi": 15000, "Siang": 20000, "Malam": 20000},
    "period_start": 1,
    "warning_threshold": 80,
    "critical_threshold": 100,
    "auto_backup": True,
    "backup_keep": 20,
    "currency": "IDR",
    "food_reserve_categories": ["bbm", "kuota", "kuliah", "personal"],
    "monthly_allocation": {"enabled": False, "amount": 0, "savings": 0, "start_date": "", "account_id": "bni"},
    "theme": "light",
}


def deep_copy_default():
    return json.loads(json.dumps(DEFAULT_SETTINGS, ensure_ascii=False))
# ==============================================================================
# PENYIMPANAN DAN MIGRASI DATA
# ==============================================================================
class FinanceStore:
    """Satu sumber data aplikasi. Semua perubahan disimpan otomatis."""

    def __init__(self, path=DATA_FILE):
        self.path = path
        self.settings = deep_copy_default()
        self.transactions = []
        self.meta = {"created_at": now_str(), "updated_at": now_str()}
        self.audit = []
        self.load()

    def empty_data(self):
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "schema_version": SCHEMA_VERSION,
            "settings": self.settings,
            "transactions": self.transactions,
            "meta": self.meta,
            "audit": self.audit,
        }

    def load(self):
        if not os.path.exists(self.path):
            self.save()
            return
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.apply(data)
        except (OSError, ValueError, TypeError):
            broken = self.path + ".broken-" + dt.datetime.now().strftime("%Y%m%d%H%M%S")
            try:
                shutil.copy2(self.path, broken)
            except OSError:
                pass
            self.settings = deep_copy_default()
            self.transactions = []
            self.meta = {"created_at": now_str(), "updated_at": now_str()}
            self.audit = []
            self.save()

    def apply(self, data):
        if not isinstance(data, dict):
            raise ValueError("Format data tidak valid.")
        settings = deep_copy_default()
        incoming = data.get("settings", {})
        if isinstance(incoming, dict):
            settings.update(incoming)
        settings["profile"] = dict(deep_copy_default()["profile"], **dict(settings.get("profile") or {}))
        settings["quick_meals"] = dict(deep_copy_default()["quick_meals"], **dict(settings.get("quick_meals") or {}))
        if "accounts" not in incoming or not isinstance(settings.get("accounts"), list) or not settings.get("accounts"):
            settings["accounts"] = deep_copy_default()["accounts"]
            # Saldo awal versi lama tetap dipertahankan dan ditempatkan pada Cash.
            legacy_opening = safe_int(settings.get("opening_balance", 0))
            for acc in settings["accounts"]:
                acc["opening_balance"] = legacy_opening if acc["id"] == "cash" else 0
        if not isinstance(settings.get("expense_categories"), list):
            settings["expense_categories"] = deep_copy_default()["expense_categories"]
        if not isinstance(settings.get("income_categories"), list):
            settings["income_categories"] = deep_copy_default()["income_categories"]
        self.settings = settings
        self.transactions = []
        for raw in data.get("transactions", []):
            clean = self.normalize_transaction(raw)
            if clean:
                self.transactions.append(clean)
        self.meta = dict(data.get("meta") or {})
        self.meta.setdefault("created_at", now_str())
        self.meta["updated_at"] = now_str()
        self.audit = list(data.get("audit") or [])[-500:]
        self.migrate()

    def migrate(self):
        self.settings["schema_version"] = SCHEMA_VERSION
        for cat in self.settings["expense_categories"]:
            cat.setdefault("active", True)
            cat.setdefault("icon", "Ã°Å¸â€œÂ¦")
            cat.setdefault("period", "monthly")
            cat.setdefault("budget", 0)
        for cat in self.settings["income_categories"]:
            cat.setdefault("active", True)
            cat.setdefault("icon", "Ã°Å¸â€™Â°")
        for acc in self.settings.get("accounts", []):
            acc.setdefault("id", uuid.uuid4().hex[:10])
            acc.setdefault("name", "Akun")
            acc.setdefault("icon", "Ã°Å¸â€˜â€º")
            acc.setdefault("type", "other")
            acc.setdefault("opening_balance", 0)
            acc.setdefault("active", True)
        accounts = self.settings.get("accounts", [])
        fallback = next((a for a in accounts if a.get("id") == "cash"), accounts[0] if accounts else None)
        for tx in self.transactions:
            tx.setdefault("id", uid("TRX"))
            tx.setdefault("created_at", tx.get("date", now_str()))
            tx.setdefault("updated_at", tx.get("created_at", now_str()))
            tx.setdefault("note", "")
            tx.setdefault("quick_label", "")
            tx.setdefault("account_id", fallback.get("id", "cash") if fallback else "cash")
            tx.setdefault("account_name", fallback.get("name", "Cash") if fallback else "Cash")
            tx.setdefault("transfer_id", "")
            tx.setdefault("transfer_role", "")
        self.meta["updated_at"] = now_str()

    def normalize_transaction(self, raw):
        if not isinstance(raw, dict):
            return None
        kind = raw.get("type", raw.get("jenis", "expense"))
        if kind in ("income", "pemasukan", "masuk"):
            kind = "income"
        elif kind in ("transfer", "transfer_in", "transfer_out"):
            kind = "transfer"
        else:
            kind = "expense"
        amount = safe_int(raw.get("amount", raw.get("nominal", raw.get("total", 0))))
        if amount <= 0:
            return None
        date_value = str(raw.get("date", raw.get("tanggal", iso_today())))[:10]
        try:
            dt.date.fromisoformat(date_value)
        except ValueError:
            date_value = iso_today()
        return {
            "id": str(raw.get("id") or uid("TRX")),
            "type": kind,
            "category_id": str(raw.get("category_id", raw.get("kategori_id", raw.get("kategori", "lainnya")))),
            "category": str(raw.get("category", raw.get("kategori_nama", raw.get("kategori", "Lainnya")))),
            "amount": amount,
            "account_id": str(raw.get("account_id", "cash")),
            "account_name": str(raw.get("account_name", "Cash")),
            "transfer_id": str(raw.get("transfer_id", "")),
            "transfer_role": str(raw.get("transfer_role", "")),
            "date": date_value,
            "time": str(raw.get("time", "00:00"))[:5],
            "note": str(raw.get("note", raw.get("catatan", ""))),
            "quick_label": str(raw.get("quick_label", "")),
            "created_at": str(raw.get("created_at", now_str())),
            "updated_at": str(raw.get("updated_at", now_str())),
        }

    def to_dict(self):
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "schema_version": SCHEMA_VERSION,
            "settings": self.settings,
            "transactions": self.transactions,
            "meta": self.meta,
            "audit": self.audit,
        }

    def save(self, path=None):
        target = path or self.path
        directory = os.path.dirname(os.path.abspath(target))
        os.makedirs(directory, exist_ok=True)
        self.meta["updated_at"] = now_str()
        data = self.to_dict()
        fd, temp_path = tempfile.mkstemp(prefix="finance_", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, target)
            return True
        except OSError:
            try:
                os.remove(temp_path)
            except OSError:
                pass
            return False

    def autosave(self, action="UPDATE", detail=""):
        self.audit.append({"time": now_str(), "action": action, "detail": detail})
        self.audit = self.audit[-500:]
        return self.save()

    def export_json(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, ensure_ascii=False, indent=2)
        return path

    def import_json(self, path, replace=True):
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or "transactions" not in data:
            raise ValueError("File JSON bukan data Mesin Pencatat Uang yang valid.")
        if replace:
            self.apply(data)
        else:
            incoming = [self.normalize_transaction(x) for x in data.get("transactions", [])]
            existing = {x["id"] for x in self.transactions}
            self.transactions.extend(x for x in incoming if x and x["id"] not in existing)
        self.autosave("IMPORT", os.path.basename(path))
        return True

    def transaction(self, transaction_id):
        return next((x for x in self.transactions if x["id"] == transaction_id), None)

    def remove_transaction(self, transaction_id):
        before = len(self.transactions)
        self.transactions = [x for x in self.transactions if x["id"] != transaction_id]
        if len(self.transactions) == before:
            return False
        self.autosave("DELETE", transaction_id)
        return True
# ==============================================================================
# AKUN / DOMPET / SALDO FIAT
# ==============================================================================
class AccountService:
    """Mengelola pemisahan aset fiat: Cash, e-wallet, bank, dan akun lain."""
    def __init__(self, store):
        self.store = store

    def all(self, active_only=False):
        rows = self.store.settings.get("accounts", [])
        return [x for x in rows if x.get("active", True)] if active_only else rows

    def active(self):
        return self.all(True)

    def get(self, account_id):
        return next((x for x in self.all(False) if x.get("id") == account_id), None)

    def name(self, account_id):
        row = self.get(account_id)
        return row.get("name", "Cash") if row else "Cash"

    def icon(self, account_id):
        row = self.get(account_id)
        return row.get("icon", "ðŸ‘›") if row else "ðŸ‘›"

    def add(self, name, icon="Ã°Å¸â€˜â€º", account_type="other", opening_balance=0):
        name = Validator.required(name, "Nama akun")
        opening_balance = Validator.nonnegative_money(opening_balance, "Saldo awal akun")
        if any(x.get("name", "").lower() == name.lower() for x in self.active()):
            raise ValidationError("Nama akun sudah ada.")
        row = {"id": uuid.uuid4().hex[:10], "name": name, "icon": icon or "Ã°Å¸â€˜â€º", "type": account_type or "other", "opening_balance": opening_balance, "active": True}
        self.store.settings.setdefault("accounts", []).append(row)
        self.store.autosave("ACCOUNT_ADD", name)
        return row

    def update(self, account_id, name, icon, account_type, opening_balance, active=True):
        row = self.get(account_id)
        if not row:
            raise ValidationError("Akun tidak ditemukan.")
        name = Validator.required(name, "Nama akun")
        opening_balance = Validator.nonnegative_money(opening_balance, "Saldo awal akun")
        row.update({"name": name, "icon": icon or "Ã°Å¸â€˜â€º", "type": account_type or "other", "opening_balance": opening_balance, "active": bool(active)})
        self.store.autosave("ACCOUNT_EDIT", account_id)
        return row

    def balance(self, account_id, date_value=None):
        row = self.get(account_id)
        if not row:
            return 0
        d = parse_date(date_value) if date_value else dt.date.today()
        total = safe_int(row.get("opening_balance", 0))
        for tx in self.store.transactions:
            if tx.get("account_id") != account_id:
                continue
            try:
                tx_date = parse_date(tx.get("date"))
            except Exception:
                continue
            if tx_date > d:
                continue
            if tx.get("type") == "income":
                total += safe_int(tx.get("amount", 0))
            elif tx.get("type") == "expense":
                total -= safe_int(tx.get("amount", 0))
            elif tx.get("type") == "transfer":
                if tx.get("transfer_role") == "in":
                    total += safe_int(tx.get("amount", 0))
                elif tx.get("transfer_role") == "out":
                    total -= safe_int(tx.get("amount", 0))
        return total

    def balances(self, date_value=None):
        return {a["id"]: self.balance(a["id"], date_value) for a in self.all(True)}

    def total_balance(self, date_value=None):
        return sum(self.balance(a["id"], date_value) for a in self.all(True))

    def transfer(self, source_id, target_id, amount, date_value=None, time_value=None, note=""):
        if source_id == target_id:
            raise ValidationError("Akun sumber dan tujuan harus berbeda.")
        source = self.get(source_id); target = self.get(target_id)
        if not source or not target or not source.get("active") or not target.get("active"):
            raise ValidationError("Akun sumber atau tujuan tidak valid.")
        amount = Validator.positive_money(amount, "Nominal transfer")
        if self.balance(source_id, date_value) < amount:
            raise ValidationError(f"Saldo {source['name']} tidak cukup untuk transfer {rp(amount)}.")
        d = dt.date.today() if date_value is None else Validator.date(date_value)
        tm = time_value or dt.datetime.now().strftime("%H:%M")
        tid = uid("TRF")
        created = now_str()
        base = {"type": "transfer", "amount": amount, "date": d.isoformat(), "time": tm[:5], "note": str(note or "").strip(), "quick_label": "", "created_at": created, "updated_at": created, "transfer_id": tid}
        out = dict(base, id=uid("TRX"), category_id="transfer", category="Transfer Antar Akun", account_id=source_id, account_name=source["name"], transfer_role="out")
        inc = dict(base, id=uid("TRX"), category_id="transfer", category="Transfer Antar Akun", account_id=target_id, account_name=target["name"], transfer_role="in")
        self.store.transactions.extend([out, inc])
        self.store.autosave("TRANSFER", f"{source['name']} -> {target['name']}:{amount}")
        return out, inc

    def deactivate(self, account_id):
        active = self.active()
        if len(active) <= 1:
            raise ValidationError("Minimal harus ada satu akun aktif.")
        row = self.get(account_id)
        if not row:
            raise ValidationError("Akun tidak ditemukan.")
        row["active"] = False
        self.store.autosave("ACCOUNT_DISABLE", account_id)

# KATEGORI DAN PERIODE
# ==============================================================================
class CategoryService:
    def __init__(self, store):
        self.store = store

    def expense_categories(self, active_only=True):
        rows = self.store.settings.get("expense_categories", [])
        return [x for x in rows if x.get("active", True)] if active_only else rows

    def income_categories(self, active_only=True):
        rows = self.store.settings.get("income_categories", [])
        return [x for x in rows if x.get("active", True)] if active_only else rows

    def expense_by_id(self, category_id):
        return next((x for x in self.expense_categories(False) if x["id"] == category_id), None)

    def income_by_id(self, category_id):
        return next((x for x in self.income_categories(False) if x["id"] == category_id), None)

    def name(self, category_id, kind="expense"):
        row = self.expense_by_id(category_id) if kind == "expense" else self.income_by_id(category_id)
        return row.get("name", "Lainnya") if row else "Lainnya"

    def icon(self, category_id, kind="expense"):
        row = self.expense_by_id(category_id) if kind == "expense" else self.income_by_id(category_id)
        return row.get("icon", "Ã°Å¸â€œÂ¦") if row else "Ã°Å¸â€œÂ¦"

    def add_expense(self, name, icon, period, budget):
        name = Validator.required(name, "Nama kategori")
        if any(x["name"].lower() == name.lower() for x in self.expense_categories(False)):
            raise ValidationError("Kategori pengeluaran sudah ada.")
        category = {"id": uuid.uuid4().hex[:10], "name": name, "icon": icon or "Ã°Å¸â€œÂ¦", "period": period, "budget": budget, "active": True}
        self.store.settings["expense_categories"].append(category)
        self.store.autosave("CATEGORY_ADD", name)
        return category

    def update_expense(self, category_id, name, icon, period, budget, active=True):
        row = self.expense_by_id(category_id)
        if not row:
            raise ValidationError("Kategori tidak ditemukan.")
        row.update({"name": Validator.required(name, "Nama kategori"), "icon": icon or "Ã°Å¸â€œÂ¦", "period": period, "budget": budget, "active": active})
        self.store.autosave("CATEGORY_EDIT", category_id)
        return row

    def add_income(self, name, icon):
        name = Validator.required(name, "Nama kategori")
        if any(x["name"].lower() == name.lower() for x in self.income_categories(False)):
            raise ValidationError("Kategori pemasukan sudah ada.")
        category = {"id": uuid.uuid4().hex[:10], "name": name, "icon": icon or "Ã°Å¸â€™Â°", "active": True}
        self.store.settings["income_categories"].append(category)
        self.store.autosave("INCOME_CATEGORY_ADD", name)
        return category

    def update_income(self, category_id, name, icon, active=True):
        row = self.income_by_id(category_id)
        if not row:
            raise ValidationError("Kategori tidak ditemukan.")
        row.update({"name": Validator.required(name, "Nama kategori"), "icon": icon or "Ã°Å¸â€™Â°", "active": active})
        self.store.autosave("INCOME_CATEGORY_EDIT", category_id)
        return row

    def set_budget(self, category_id, amount, period):
        row = self.expense_by_id(category_id)
        if not row:
            raise ValidationError("Kategori tidak ditemukan.")
        row["budget"] = Validator.nonnegative_money(amount, "Anggaran")
        row["period"] = Validator.choice(period, ("daily", "biweekly", "monthly"), "Periode")
        self.store.autosave("BUDGET_EDIT", category_id)
        return row


class PeriodService:
    def __init__(self, store):
        self.store = store

    def biweekly_period(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        start_day = safe_int(self.store.settings.get("period_start", 1), 1)
        start_day = clamp(start_day, 1, 15)
        if start_day == 1:
            if d.day <= 14:
                start = d.replace(day=1)
                end = d.replace(day=14)
                label = "Periode 1 (1Ã¢â‚¬â€œ14)"
            else:
                start = d.replace(day=15)
                end = month_end(d)
                label = f"Periode 2 (15Ã¢â‚¬â€œ{end.day})"
            return start, end, label
        # Mode fleksibel: periode pertama dimulai pada period_start.
        if d.day < start_day:
            prev = d.replace(day=1) - dt.timedelta(days=1)
            start = prev.replace(day=start_day)
            end = d.replace(day=start_day) - dt.timedelta(days=1)
            return start, end, "Periode sebelum tanggal mulai"
        first_end_day = min(start_day + 13, days_in_month(d.year, d.month))
        if d.day <= first_end_day:
            return d.replace(day=start_day), d.replace(day=first_end_day), "Periode 1"
        second_start = d.replace(day=first_end_day + 1)
        return second_start, month_end(d), "Periode 2"

    def contains(self, date_value, period):
        d = parse_date(date_value)
        start, end, _ = self.biweekly_period(d)
        return start <= d <= end

    def remaining_days(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        return max(1, (month_end(d) - d).days + 1)

    def current_period_label(self):
        return self.biweekly_period(dt.date.today())[2]
# ==============================================================================
# TRANSACTION SERVICE
# ==============================================================================
class TransactionService:
    def __init__(self, store):
        self.store = store
        self.categories = CategoryService(store)
        self.accounts = AccountService(store)

    def add(self, kind, category_id, amount, date_value=None, time_value=None, note="", quick_label="", account_id="cash"):
        kind = Validator.choice(kind, ("income", "expense"), "Jenis transaksi")
        amount = Validator.positive_money(amount, "Nominal")
        d = dt.date.today() if date_value is None else Validator.date(date_value)
        category = self.categories.name(category_id, kind)
        account = self.accounts.get(account_id) or self.accounts.get("cash") or (self.accounts.active()[0] if self.accounts.active() else None)
        if not account:
            raise ValidationError("Belum ada akun aktif.")
        tx = {
            "id": uid("TRX"),
            "type": kind,
            "category_id": category_id,
            "category": category,
            "amount": amount,
            "account_id": account["id"],
            "account_name": account["name"],
            "transfer_id": "",
            "transfer_role": "",
            "date": d.isoformat(),
            "time": time_value or dt.datetime.now().strftime("%H:%M"),
            "note": str(note or "").strip(),
            "quick_label": str(quick_label or "").strip(),
            "created_at": now_str(),
            "updated_at": now_str(),
        }
        self.store.transactions.append(tx)
        self.store.autosave("CREATE", f"{kind}:{category}:{amount}")
        return tx

    def update(self, transaction_id, kind, category_id, amount, date_value, time_value, note, quick_label="", account_id="cash"):
        tx = self.store.transaction(transaction_id)
        if not tx:
            raise ValidationError("Transaksi tidak ditemukan.")
        amount = Validator.positive_money(amount, "Nominal")
        d = Validator.date(date_value)
        account = self.accounts.get(account_id) or self.accounts.get("cash")
        if not account:
            raise ValidationError("Akun tidak ditemukan.")
        tx.update({
            "type": kind,
            "category_id": category_id,
            "category": self.categories.name(category_id, kind),
            "amount": amount,
            "account_id": account["id"],
            "account_name": account["name"],
            "date": d.isoformat(),
            "time": str(time_value or "00:00")[:5],
            "note": str(note or "").strip(),
            "quick_label": str(quick_label or "").strip(),
            "updated_at": now_str(),
        })
        self.store.autosave("EDIT", transaction_id)
        return tx

    def delete(self, transaction_id):
        return self.store.remove_transaction(transaction_id)

    def all(self, newest=True):
        rows = list(self.store.transactions)
        rows.sort(key=lambda x: (x.get("date", ""), x.get("time", ""), x.get("created_at", "")), reverse=newest)
        return rows

    def filter(self, period="Semua", kind="Semua", category="Semua", start=None, end=None):
        today = dt.date.today()
        rows = []
        for tx in self.all():
            try:
                d = parse_date(tx["date"])
            except Exception:
                continue
            include = True
            if period == "Hari Ini":
                include = d == today
            elif period == "2 Minggu Ini":
                include = d >= today - dt.timedelta(days=13) and d <= today
            elif period == "Bulan Ini":
                include = month_key(d) == month_key(today)
            elif period == "Bulan Lalu":
                prev = month_start(today) - dt.timedelta(days=1)
                include = month_key(d) == month_key(prev)
            if include and kind != "Semua":
                include = (kind == "Pemasukan" and tx["type"] == "income") or (kind == "Pengeluaran" and tx["type"] == "expense")
            if include and category != "Semua":
                include = tx.get("category") == category or tx.get("category_id") == category
            if include and start:
                include = d >= parse_date(start)
            if include and end:
                include = d <= parse_date(end)
            if include:
                rows.append(tx)
        return rows

    def income(self, rows=None):
        rows = self.store.transactions if rows is None else rows
        return sum(x["amount"] for x in rows if x["type"] == "income")

    def expense(self, rows=None):
        rows = self.store.transactions if rows is None else rows
        return sum(x["amount"] for x in rows if x["type"] == "expense")

    def monthly_rows(self, date_value=None):
        key = month_key(date_value)
        return [x for x in self.store.transactions if month_key(x["date"]) == key]

    def monthly_income(self, date_value=None):
        return self.income(self.monthly_rows(date_value))

    def monthly_expense(self, date_value=None):
        return self.expense(self.monthly_rows(date_value))

    def today_expense(self, category_id=None):
        rows = [x for x in self.store.transactions if x["type"] == "expense" and x["date"] == iso_today()]
        if category_id:
            rows = [x for x in rows if x["category_id"] == category_id]
        return sum(x["amount"] for x in rows)
# ==============================================================================
# BUDGET ENGINE DAN JATAH MAKAN
# ==============================================================================
class BudgetEngine:
    def __init__(self, store):
        self.store = store
        self.transactions = TransactionService(store)
        self.periods = PeriodService(store)
        self.categories = CategoryService(store)

    def budget_for(self, category, date_value=None):
        if isinstance(category, str):
            row = self.categories.expense_by_id(category)
        else:
            row = category
        if not row:
            return 0
        budget = safe_int(row.get("budget", 0))
        period = row.get("period", "monthly")
        if period == "biweekly":
            return budget
        if period == "daily":
            return budget
        return budget

    def rows_for_category(self, category_id, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        row = self.categories.expense_by_id(category_id)
        if not row:
            return []
        period = row.get("period", "monthly")
        if period == "monthly":
            key = month_key(d)
            return [x for x in self.store.transactions if x["type"] == "expense" and x["category_id"] == category_id and month_key(x["date"]) == key]
        if period == "biweekly":
            start, end, _ = self.periods.biweekly_period(d)
            return [x for x in self.store.transactions if x["type"] == "expense" and x["category_id"] == category_id and start <= parse_date(x["date"]) <= end]
        return [x for x in self.store.transactions if x["type"] == "expense" and x["category_id"] == category_id and x["date"] == d.isoformat()]

    def spent(self, category_id, date_value=None):
        return sum(x["amount"] for x in self.rows_for_category(category_id, date_value))

    def budget_status(self, category_id, date_value=None):
        row = self.categories.expense_by_id(category_id)
        if not row:
            return {"budget": 0, "spent": 0, "remaining": 0, "percent": 0, "status": "unknown"}
        budget = self.budget_for(row, date_value)
        spent = self.spent(category_id, date_value)
        remaining = budget - spent
        percent = (spent / budget * 100) if budget else (100 if spent else 0)
        threshold = safe_int(self.store.settings.get("warning_threshold", 80))
        critical = safe_int(self.store.settings.get("critical_threshold", 100))
        if percent >= critical:
            status = "danger"
        elif percent >= threshold:
            status = "warning"
        else:
            status = "safe"
        return {"budget": budget, "spent": spent, "remaining": remaining, "percent": percent, "status": status, "period": row.get("period", "monthly")}

    def total_reserved_obligations(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        reserved = 0
        reserve_ids = set(self.store.settings.get("food_reserve_categories", []))
        for row in self.categories.expense_categories():
            if row["id"] not in reserve_ids:
                continue
            status = self.budget_status(row["id"], d)
            reserved += max(0, status["remaining"])
        return reserved

    def current_available_balance(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        income = sum(x["amount"] for x in self.store.transactions if x["type"] == "income" and parse_date(x["date"]) <= d)
        expense = sum(x["amount"] for x in self.store.transactions if x["type"] == "expense" and parse_date(x["date"]) <= d)
        return safe_int(self.store.settings.get("opening_balance", 0)) + income - expense

    def safe_food_daily(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        food = self.categories.expense_by_id("makan")
        if not food:
            return {"safe": 0, "remaining_food_budget": 0, "reserved": 0, "remaining_days": self.periods.remaining_days(d), "spent_today": 0, "status": "danger"}
        food_budget = self.budget_for(food, d)
        food_spent = self.spent("makan", d)
        remaining_food = max(0, food_budget - food_spent)
        reserved = self.total_reserved_obligations(d)
        balance = self.current_available_balance(d)
        available_for_food = max(0, balance - reserved)
        remaining_days = self.periods.remaining_days(d)
        safe = min(remaining_food, int(available_for_food / remaining_days))
        spent_today = self.transactions.today_expense("makan")
        if spent_today > safe:
            status = "danger"
        elif spent_today >= safe * 0.8 and safe > 0:
            status = "warning"
        else:
            status = "safe"
        return {"safe": max(0, safe), "remaining_food_budget": remaining_food, "reserved": reserved, "remaining_days": remaining_days, "spent_today": spent_today, "status": status, "balance": balance, "available_for_food": available_for_food}

    def monthly_allocation_status(self, date_value=None):
        """Batas pengeluaran harian untuk siklus penerimaan bulanan fleksibel."""
        d = dt.date.today() if date_value is None else parse_date(date_value)
        cfg = self.store.settings.get("monthly_allocation", {}) or {}
        amount = max(0, safe_int(cfg.get("amount", 0)))
        savings = max(0, safe_int(cfg.get("savings", 0)))
        spending_budget = max(0, amount - savings)
        raw_start = str(cfg.get("start_date", "") or "")
        if not raw_start:
            return {"configured": False, "safe": 0, "amount": amount, "savings": savings,
                    "spending_budget": spending_budget, "spent": 0, "remaining": spending_budget,
                    "remaining_days": 0, "period_start": "", "period_end": "", "account_id": cfg.get("account_id", "")}
        try:
            anchor = parse_date(raw_start)
        except Exception:
            return {"configured": False, "safe": 0, "amount": amount, "savings": savings,
                    "spending_budget": spending_budget, "spent": 0, "remaining": spending_budget,
                    "remaining_days": 0, "period_start": "", "period_end": "", "account_id": cfg.get("account_id", "")}
        def month_anchor(year, month):
            return dt.date(year, month, min(anchor.day, days_in_month(year, month)))
        # Determine the latest monthly receipt date that is not after d.
        month_index = d.year * 12 + d.month - 1
        anchor_index = anchor.year * 12 + anchor.month - 1
        if month_index < anchor_index:
            start = anchor
        else:
            start = month_anchor(d.year, d.month)
            if start > d:
                prev_index = month_index - 1
                py, pm0 = divmod(prev_index, 12)
                start = month_anchor(py, pm0 + 1)
        next_index = start.year * 12 + start.month
        ny, nm0 = divmod(next_index, 12)
        next_start = dt.date(ny, nm0 + 1, min(anchor.day, days_in_month(ny, nm0 + 1)))
        end = next_start - dt.timedelta(days=1)
        expenses = [x for x in self.store.transactions
                    if x.get("type") == "expense" and start <= parse_date(x.get("date")) <= d]
        spent = sum(safe_int(x.get("amount", 0)) for x in expenses)
        remaining = max(0, spending_budget - spent)
        remaining_days = max(1, (end - d).days)
        safe = remaining // remaining_days
        return {"configured": True, "safe": safe, "amount": amount, "savings": savings,
                "spending_budget": spending_budget, "spent": spent, "remaining": remaining,
                "remaining_days": remaining_days, "period_start": start.isoformat(),
                "period_end": end.isoformat(), "account_id": cfg.get("account_id", "")}

    def summary(self, date_value=None):
        rows = []
        for cat in self.categories.expense_categories():
            s = self.budget_status(cat["id"], date_value)
            rows.append(dict(cat, **s))
        return rows
# ==============================================================================
# ANALYTICS
# ==============================================================================
class AnalyticsService:
    def __init__(self, store):
        self.store = store
        self.tx = TransactionService(store)
        self.budget = BudgetEngine(store)
        self.categories = CategoryService(store)
        self.accounts = AccountService(store)

    def balance(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        income = sum(
            x["amount"]
            for x in self.store.transactions
            if x["type"] == "income" and parse_date(x["date"]) <= d
        )
        expense = sum(
            x["amount"]
            for x in self.store.transactions
            if x["type"] == "expense" and parse_date(x["date"]) <= d
        )
        return safe_int(self.store.settings.get("opening_balance", 0)) + income - expense
    
    def month_summary(self, date_value=None):
        rows = self.tx.monthly_rows(date_value)
        income = self.tx.income(rows)
        expense = self.tx.expense(rows)
        return {"income": income, "expense": expense, "net": income - expense, "transactions": len(rows), "balance": self.balance(date_value)}

    def category_totals(self, date_value=None):
        totals = defaultdict(int)
        for x in self.tx.monthly_rows(date_value):
            if x["type"] == "expense":
                totals[x["category"]] += x["amount"]
        return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))

    def daily_totals(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        start = month_start(d)
        totals = {day: 0 for day in range(1, days_in_month(d.year, d.month) + 1)}
        for x in self.store.transactions:
            if x["type"] != "expense":
                continue
            try:
                xd = parse_date(x["date"])
            except Exception:
                continue
            if start <= xd <= month_end(d):
                totals[xd.day] += x["amount"]
        return totals

    def food_analysis(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        rows = [x for x in self.tx.monthly_rows(d) if x["type"] == "expense" and x["category_id"] == "makan"]
        by_quick = defaultdict(int)
        for x in rows:
            label = x.get("quick_label") or "Lainnya"
            by_quick[label] += x["amount"]
        days = defaultdict(int)
        for x in rows:
            days[x["date"]] += x["amount"]
        avg = statistics.mean(days.values()) if days else 0
        highest = max(days.items(), key=lambda x: x[1], default=(None, 0))
        lowest = min(days.items(), key=lambda x: x[1], default=(None, 0))
        return {"total": sum(x["amount"] for x in rows), "transactions": len(rows), "daily": dict(days), "quick": dict(by_quick), "average_day": avg, "highest": highest, "lowest": lowest}

    def top_expense(self, date_value=None):
        totals = self.category_totals(date_value)
        return next(iter(totals.items()), ("-", 0))

    def averages(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        rows = self.tx.monthly_rows(d)
        expenses = [x["amount"] for x in rows if x["type"] == "expense"]
        food = [x["amount"] for x in rows if x["type"] == "expense" and x["category_id"] == "makan"]
        daily = self.daily_totals(d)
        active_days = [v for v in daily.values() if v > 0]
        return {"avg_transaction": statistics.mean(expenses) if expenses else 0, "avg_food_transaction": statistics.mean(food) if food else 0, "avg_daily_spend": statistics.mean(active_days) if active_days else 0}

    def status(self, date_value=None):
        d = dt.date.today() if date_value is None else parse_date(date_value)
        safe_food = self.budget.safe_food_daily(d)
        categories = self.budget.summary(d)
        if any(x["status"] == "danger" for x in categories):
            return "danger", "Ada anggaran yang sudah melewati batas."
        if safe_food["status"] == "danger":
            return "danger", "Pengeluaran makan hari ini sudah di atas jatah aman."
        if any(x["status"] == "warning" for x in categories) or safe_food["status"] == "warning":
            return "warning", "Keuangan masih terkendali, tetapi perlu lebih berhati-hati."
        return "safe", "Kondisi keuangan masih aman berdasarkan anggaran saat ini."
# ==============================================================================
# BACKUP, EXPORT, DAN DATA GOVERNANCE
# ==============================================================================
class BackupService:
    def __init__(self, store):
        self.store = store
        os.makedirs(BACKUP_DIR, exist_ok=True)
        os.makedirs(EXPORT_DIR, exist_ok=True)

    def create(self, label="manual"):
        if not os.path.exists(self.store.path):
            self.store.save()
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        target = os.path.join(BACKUP_DIR, f"data_keuangan_{label}_{stamp}.json")
        shutil.copy2(self.store.path, target)
        self.cleanup()
        return target

    def cleanup(self):
        keep = max(1, safe_int(self.store.settings.get("backup_keep", 20)))
        files = sorted(Path(BACKUP_DIR).glob("data_keuangan_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[keep:]:
            try:
                old.unlink()
            except OSError:
                pass

    def list_backups(self):
        files = sorted(Path(BACKUP_DIR).glob("data_keuangan_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [str(x) for x in files]

    def restore(self, path):
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or data.get("app") != APP_NAME:
            raise ValueError("Backup bukan milik Mesin Pencatat Uang.")
        before = self.store.path + ".before-restore-" + dt.datetime.now().strftime("%Y%m%d%H%M%S")
        if os.path.exists(self.store.path):
            shutil.copy2(self.store.path, before)
        self.store.apply(data)
        self.store.save()
        return True


class ExportService:
    def __init__(self, store):
        self.store = store

    def csv_transactions(self, path, rows=None):
        rows = self.store.transactions if rows is None else rows
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["ID", "Tanggal", "Waktu", "Jenis", "Kategori", "Nominal", "Catatan", "Quick Add"])
            for x in rows:
                writer.writerow([x["id"], x["date"], x["time"], "Pemasukan" if x["type"] == "income" else "Pengeluaran", x["category"], x["amount"], x["note"], x.get("quick_label", "")])
        return path

    def csv_budget(self, path, rows):
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["Kategori", "Periode", "Anggaran", "Terpakai", "Tersisa", "Persentase"])
            for x in rows:
                writer.writerow([x["name"], x.get("period", "monthly"), x["budget"], x["spent"], x["remaining"], round(x["percent"], 2)])
        return path
# ==============================================================================
# WIDGET HELPER
# ==============================================================================
def styled_entry(parent, variable=None, **kwargs):
    entry = tk.Entry(parent, textvariable=variable, bg=T.CARD, fg=T.TEXT, insertbackground=T.TEXT, relief="flat", highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY, font=F(10), **kwargs)
    return entry


def styled_text(parent, **kwargs):
    return tk.Text(parent, bg=T.CARD, fg=T.TEXT, insertbackground=T.TEXT, relief="flat", highlightthickness=1, highlightbackground=T.BORDER, highlightcolor=T.PRIMARY, font=F(10), **kwargs)


def clear_frame(frame):
    for child in frame.winfo_children():
        child.destroy()


def make_button(parent, text, command, kind="primary", width=None):
    colors = {
        "primary": (T.PRIMARY, "white"),
        "secondary": (T.PRIMARY_SOFT, T.PRIMARY),
        "danger": (T.DANGER_SOFT, T.DANGER),
        "success": (T.SUCCESS, "white"),
        "warning": (T.WARN_SOFT, T.WARN),
        "neutral": (T.BG, T.TEXT),
    }
    bg, fg = colors.get(kind, colors["primary"])
    btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=shade(bg, -7), activeforeground=fg, relief="flat", bd=0, cursor="hand2", font=F(9, "bold"), padx=12, pady=7)
    if width:
        btn.configure(width=width)
    return btn


def card(parent, padx=18, pady=16):
    frame = tk.Frame(parent, bg=T.CARD, highlightbackground=T.BORDER, highlightthickness=1)
    inner = tk.Frame(frame, bg=T.CARD)
    inner.pack(fill="both", expand=True, padx=padx, pady=pady)
    return frame, inner


def set_tree_style():
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("Treeview", background=T.CARD, foreground=T.TEXT, fieldbackground=T.CARD, rowheight=34, font=F(9), borderwidth=0)
    style.configure("Treeview.Heading", background=T.BG, foreground=T.MUTED, font=F(9, "bold"), relief="flat")
    style.map("Treeview", background=[("selected", T.PRIMARY_SOFT)], foreground=[("selected", T.TEXT)])
    style.configure("TCombobox", fieldbackground=T.CARD, background=T.CARD, foreground=T.TEXT, font=F(9))


def money_label(parent, value, color=T.TEXT, size=18):
    return tk.Label(parent, text=rp(value), bg=T.CARD, fg=color, font=F(size, "bold"))



class FinanceRules:
    """Dokumentasi aturan bisnis yang juga dapat dipanggil dari kode lain."""
    APP = APP_NAME
    DATA_FILENAME = "data_keuangan_kost.json"
    INCOME_TYPES = ("income", "pemasukan", "masuk")
    EXPENSE_TYPES = ("expense", "pengeluaran", "keluar")
    TRANSFER_TYPE = "transfer"
    PERIODS = ("daily", "biweekly", "monthly")
    HISTORY_FILTERS = ("Semua", "Hari Ini", "2 Minggu Ini", "Bulan Ini", "Bulan Lalu")
    QUICK_MEALS = ("Pagi", "Siang", "Malam")
    NAVIGATION = ("dashboard", "income", "expense", "food", "budget", "statistics", "history", "settings", "data")

    @classmethod
    def balance_formula(cls):
        return "Saldo Akun = Saldo Awal Akun + Pemasukan - Pengeluaran + Transfer Masuk - Transfer Keluar"

    @classmethod
    def food_formula(cls):
        return "Jatah Aman = min(Sisa Anggaran Makan, floor((Saldo - Cadangan Kewajiban) / Sisa Hari))"

    @classmethod
    def budget_formula(cls):
        return "Anggaran Tersisa = Anggaran Periode - Pengeluaran Kategori Periode"

    @classmethod
    def supported_periods(cls):
        return {"daily": "Harian", "biweekly": "2 Mingguan", "monthly": "Bulanan"}

    @classmethod
    def supported_history(cls):
        return list(cls.HISTORY_FILTERS)


class DataContract:
    """Kontrak field transaksi untuk mencegah format data berubah sembarangan."""
    FIELDS = ("id", "type", "category_id", "category", "amount", "account_id", "account_name", "date", "time", "note", "quick_label", "transfer_id", "transfer_role", "created_at", "updated_at")

    @classmethod
    def valid(cls, transaction):
        return isinstance(transaction, dict) and all(field in transaction for field in cls.FIELDS)

    @classmethod
    def required_fields(cls):
        return list(cls.FIELDS)

    @classmethod
    def describe(cls):
        return {
            "id": "ID unik transaksi",
            "type": "income atau expense",
            "category_id": "ID kategori",
            "category": "Nama kategori saat transaksi dibuat",
            "amount": "Nominal positif dalam rupiah",
            "account_id": "Akun sumber/tujuan transaksi",
            "account_name": "Nama akun saat transaksi dibuat",
            "date": "Tanggal YYYY-MM-DD",
            "time": "Waktu HH:MM",
            "note": "Catatan bebas",
            "quick_label": "Pagi/Siang/Malam bila memakai Quick Add",
            "created_at": "Waktu pembuatan",
            "updated_at": "Waktu perubahan terakhir",
        }
# ==============================================================================
# UTILITAS LAPORAN, DIAGNOSTIK, DAN KOMPATIBILITAS
# ==============================================================================
class ReportService:
    def __init__(self, store):
        self.store = store
        self.tx = TransactionService(store)
        self.analytics = AnalyticsService(store)
        self.budget = BudgetEngine(store)

    def monthly_report(self, date_value=None):
        summary = self.analytics.month_summary(date_value)
        categories = self.analytics.category_totals(date_value)
        food = self.analytics.food_analysis(date_value)
        return {"summary": summary, "categories": categories, "food": food, "budgets": self.budget.summary(date_value)}

    def text_report(self, date_value=None):
        data = self.monthly_report(date_value)
        s = data["summary"]
        lines = [
            f"{APP_NAME} - LAPORAN BULANAN",
            f"Periode: {month_key(date_value)}",
            "",
            f"Saldo: {rp(s['balance'])}",
            f"Pemasukan: {rp(s['income'])}",
            f"Pengeluaran: {rp(s['expense'])}",
            f"Selisih: {rp(s['net'])}",
            "",
            "Pengeluaran per kategori:",
        ]
        for name, amount in data["categories"].items():
            lines.append(f"- {name}: {rp(amount)}")
        lines += ["", f"Total makan: {rp(data['food']['total'])}"]
        return "\n".join(lines)

    def export_text(self, path, date_value=None):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.text_report(date_value))
        return path


class Diagnostics:
    @staticmethod
    def check_store(store):
        issues = []
        if not isinstance(store.transactions, list):
            issues.append("transactions bukan list")
        if not isinstance(store.settings, dict):
            issues.append("settings bukan dictionary")
        ids = [x.get("id") for x in store.transactions if isinstance(x, dict)]
        if len(ids) != len(set(ids)):
            issues.append("terdapat ID transaksi duplikat")
        for tx in store.transactions:
            if not DataContract.valid(tx):
                issues.append(f"format transaksi tidak lengkap: {tx.get('id', '?')}")
            if safe_int(tx.get("amount", 0)) <= 0:
                issues.append(f"nominal transaksi tidak valid: {tx.get('id', '?')}")
        return issues

    @staticmethod
    def repair(store):
        clean = []
        seen = set()
        for raw in store.transactions:
            tx = store.normalize_transaction(raw)
            if not tx or tx["id"] in seen:
                continue
            seen.add(tx["id"]); clean.append(tx)
        store.transactions = clean
        store.migrate()
        store.save()
        return Diagnostics.check_store(store)

    @staticmethod
    def snapshot(store):
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "schema": SCHEMA_VERSION,
            "transactions": len(store.transactions),
            "expense_categories": len(store.settings.get("expense_categories", [])),
            "income_categories": len(store.settings.get("income_categories", [])),
            "data_exists": os.path.exists(store.path),
        }
class FinanceUtility001:
    """Utility extension 001 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_001"
    INDEX = 1

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility001.normalize_label(value).title()
class FinanceUtility002:
    """Utility extension 002 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_002"
    INDEX = 2

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility002.normalize_label(value).title()
class FinanceUtility003:
    """Utility extension 003 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_003"
    INDEX = 3

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility003.normalize_label(value).title()
class FinanceUtility004:
    """Utility extension 004 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_004"
    INDEX = 4

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility004.normalize_label(value).title()
class FinanceUtility005:
    """Utility extension 005 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_005"
    INDEX = 5

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility005.normalize_label(value).title()
class FinanceUtility006:
    """Utility extension 006 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_006"
    INDEX = 6

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility006.normalize_label(value).title()
class FinanceUtility007:
    """Utility extension 007 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_007"
    INDEX = 7

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility007.normalize_label(value).title()
class FinanceUtility008:
    """Utility extension 008 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_008"
    INDEX = 8

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility008.normalize_label(value).title()
class FinanceUtility009:
    """Utility extension 009 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_009"
    INDEX = 9

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility009.normalize_label(value).title()
class FinanceUtility010:
    """Utility extension 010 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_010"
    INDEX = 10

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility010.normalize_label(value).title()
class FinanceUtility011:
    """Utility extension 011 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_011"
    INDEX = 11

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility011.normalize_label(value).title()
class FinanceUtility012:
    """Utility extension 012 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_012"
    INDEX = 12

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility012.normalize_label(value).title()
class FinanceUtility013:
    """Utility extension 013 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_013"
    INDEX = 13

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility013.normalize_label(value).title()
class FinanceUtility014:
    """Utility extension 014 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_014"
    INDEX = 14

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility014.normalize_label(value).title()
class FinanceUtility015:
    """Utility extension 015 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_015"
    INDEX = 15

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility015.normalize_label(value).title()
class FinanceUtility016:
    """Utility extension 016 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_016"
    INDEX = 16

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility016.normalize_label(value).title()
class FinanceUtility017:
    """Utility extension 017 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_017"
    INDEX = 17

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility017.normalize_label(value).title()
class FinanceUtility018:
    """Utility extension 018 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_018"
    INDEX = 18

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility018.normalize_label(value).title()
class FinanceUtility019:
    """Utility extension 019 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_019"
    INDEX = 19

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility019.normalize_label(value).title()
class FinanceUtility020:
    """Utility extension 020 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_020"
    INDEX = 20

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility020.normalize_label(value).title()
class FinanceUtility021:
    """Utility extension 021 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_021"
    INDEX = 21

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility021.normalize_label(value).title()
class FinanceUtility022:
    """Utility extension 022 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_022"
    INDEX = 22

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility022.normalize_label(value).title()
class FinanceUtility023:
    """Utility extension 023 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_023"
    INDEX = 23

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility023.normalize_label(value).title()
class FinanceUtility024:
    """Utility extension 024 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_024"
    INDEX = 24

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility024.normalize_label(value).title()
class FinanceUtility025:
    """Utility extension 025 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_025"
    INDEX = 25

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility025.normalize_label(value).title()
class FinanceUtility026:
    """Utility extension 026 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_026"
    INDEX = 26

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility026.normalize_label(value).title()
class FinanceUtility027:
    """Utility extension 027 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_027"
    INDEX = 27

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility027.normalize_label(value).title()
class FinanceUtility028:
    """Utility extension 028 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_028"
    INDEX = 28

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility028.normalize_label(value).title()
class FinanceUtility029:
    """Utility extension 029 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_029"
    INDEX = 29

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility029.normalize_label(value).title()
class FinanceUtility030:
    """Utility extension 030 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_030"
    INDEX = 30

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility030.normalize_label(value).title()
class FinanceUtility031:
    """Utility extension 031 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_031"
    INDEX = 31

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility031.normalize_label(value).title()
class FinanceUtility032:
    """Utility extension 032 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_032"
    INDEX = 32

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility032.normalize_label(value).title()
class FinanceUtility033:
    """Utility extension 033 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_033"
    INDEX = 33

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility033.normalize_label(value).title()
class FinanceUtility034:
    """Utility extension 034 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_034"
    INDEX = 34

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility034.normalize_label(value).title()
class FinanceUtility035:
    """Utility extension 035 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_035"
    INDEX = 35

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility035.normalize_label(value).title()
class FinanceUtility036:
    """Utility extension 036 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_036"
    INDEX = 36

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility036.normalize_label(value).title()
class FinanceUtility037:
    """Utility extension 037 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_037"
    INDEX = 37

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility037.normalize_label(value).title()
class FinanceUtility038:
    """Utility extension 038 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_038"
    INDEX = 38

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility038.normalize_label(value).title()
class FinanceUtility039:
    """Utility extension 039 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_039"
    INDEX = 39

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility039.normalize_label(value).title()
class FinanceUtility040:
    """Utility extension 040 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_040"
    INDEX = 40

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility040.normalize_label(value).title()
class FinanceUtility041:
    """Utility extension 041 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_041"
    INDEX = 41

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility041.normalize_label(value).title()
class FinanceUtility042:
    """Utility extension 042 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_042"
    INDEX = 42

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility042.normalize_label(value).title()
class FinanceUtility043:
    """Utility extension 043 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_043"
    INDEX = 43

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility043.normalize_label(value).title()
class FinanceUtility044:
    """Utility extension 044 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_044"
    INDEX = 44

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility044.normalize_label(value).title()
class FinanceUtility045:
    """Utility extension 045 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_045"
    INDEX = 45

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility045.normalize_label(value).title()
class FinanceUtility046:
    """Utility extension 046 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_046"
    INDEX = 46

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility046.normalize_label(value).title()
class FinanceUtility047:
    """Utility extension 047 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_047"
    INDEX = 47

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility047.normalize_label(value).title()
class FinanceUtility048:
    """Utility extension 048 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_048"
    INDEX = 48

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility048.normalize_label(value).title()
class FinanceUtility049:
    """Utility extension 049 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_049"
    INDEX = 49

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility049.normalize_label(value).title()
class FinanceUtility050:
    """Utility extension 050 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_050"
    INDEX = 50

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility050.normalize_label(value).title()
class FinanceUtility051:
    """Utility extension 051 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_051"
    INDEX = 51

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility051.normalize_label(value).title()
class FinanceUtility052:
    """Utility extension 052 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_052"
    INDEX = 52

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility052.normalize_label(value).title()
class FinanceUtility053:
    """Utility extension 053 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_053"
    INDEX = 53

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility053.normalize_label(value).title()
class FinanceUtility054:
    """Utility extension 054 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_054"
    INDEX = 54

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility054.normalize_label(value).title()
class FinanceUtility055:
    """Utility extension 055 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_055"
    INDEX = 55

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility055.normalize_label(value).title()
class FinanceUtility056:
    """Utility extension 056 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_056"
    INDEX = 56

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility056.normalize_label(value).title()
class FinanceUtility057:
    """Utility extension 057 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_057"
    INDEX = 57

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility057.normalize_label(value).title()
class FinanceUtility058:
    """Utility extension 058 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_058"
    INDEX = 58

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility058.normalize_label(value).title()
class FinanceUtility059:
    """Utility extension 059 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_059"
    INDEX = 59

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility059.normalize_label(value).title()
class FinanceUtility060:
    """Utility extension 060 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_060"
    INDEX = 60

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility060.normalize_label(value).title()
class FinanceUtility061:
    """Utility extension 061 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_061"
    INDEX = 61

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility061.normalize_label(value).title()
class FinanceUtility062:
    """Utility extension 062 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_062"
    INDEX = 62

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility062.normalize_label(value).title()
class FinanceUtility063:
    """Utility extension 063 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_063"
    INDEX = 63

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility063.normalize_label(value).title()
class FinanceUtility064:
    """Utility extension 064 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_064"
    INDEX = 64

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility064.normalize_label(value).title()
class FinanceUtility065:
    """Utility extension 065 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_065"
    INDEX = 65

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility065.normalize_label(value).title()
class FinanceUtility066:
    """Utility extension 066 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_066"
    INDEX = 66

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility066.normalize_label(value).title()
class FinanceUtility067:
    """Utility extension 067 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_067"
    INDEX = 67

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility067.normalize_label(value).title()
class FinanceUtility068:
    """Utility extension 068 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_068"
    INDEX = 68

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility068.normalize_label(value).title()
class FinanceUtility069:
    """Utility extension 069 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_069"
    INDEX = 69

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility069.normalize_label(value).title()
class FinanceUtility070:
    """Utility extension 070 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_070"
    INDEX = 70

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility070.normalize_label(value).title()
class FinanceUtility071:
    """Utility extension 071 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_071"
    INDEX = 71

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility071.normalize_label(value).title()
class FinanceUtility072:
    """Utility extension 072 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_072"
    INDEX = 72

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility072.normalize_label(value).title()
class FinanceUtility073:
    """Utility extension 073 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_073"
    INDEX = 73

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility073.normalize_label(value).title()
class FinanceUtility074:
    """Utility extension 074 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_074"
    INDEX = 74

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility074.normalize_label(value).title()
class FinanceUtility075:
    """Utility extension 075 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_075"
    INDEX = 75

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility075.normalize_label(value).title()
class FinanceUtility076:
    """Utility extension 076 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_076"
    INDEX = 76

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility076.normalize_label(value).title()
class FinanceUtility077:
    """Utility extension 077 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_077"
    INDEX = 77

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility077.normalize_label(value).title()
class FinanceUtility078:
    """Utility extension 078 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_078"
    INDEX = 78

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility078.normalize_label(value).title()
class FinanceUtility079:
    """Utility extension 079 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_079"
    INDEX = 79

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility079.normalize_label(value).title()
class FinanceUtility080:
    """Utility extension 080 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_080"
    INDEX = 80

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility080.normalize_label(value).title()
class FinanceUtility081:
    """Utility extension 081 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_081"
    INDEX = 81

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility081.normalize_label(value).title()
class FinanceUtility082:
    """Utility extension 082 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_082"
    INDEX = 82

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility082.normalize_label(value).title()
class FinanceUtility083:
    """Utility extension 083 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_083"
    INDEX = 83

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility083.normalize_label(value).title()
class FinanceUtility084:
    """Utility extension 084 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_084"
    INDEX = 84

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility084.normalize_label(value).title()
class FinanceUtility085:
    """Utility extension 085 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_085"
    INDEX = 85

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility085.normalize_label(value).title()
class FinanceUtility086:
    """Utility extension 086 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_086"
    INDEX = 86

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility086.normalize_label(value).title()
class FinanceUtility087:
    """Utility extension 087 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_087"
    INDEX = 87

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility087.normalize_label(value).title()
class FinanceUtility088:
    """Utility extension 088 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_088"
    INDEX = 88

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility088.normalize_label(value).title()
class FinanceUtility089:
    """Utility extension 089 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_089"
    INDEX = 89

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility089.normalize_label(value).title()
class FinanceUtility090:
    """Utility extension 090 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_090"
    INDEX = 90

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility090.normalize_label(value).title()
class FinanceUtility091:
    """Utility extension 091 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_091"
    INDEX = 91

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility091.normalize_label(value).title()
class FinanceUtility092:
    """Utility extension 092 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_092"
    INDEX = 92

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility092.normalize_label(value).title()
class FinanceUtility093:
    """Utility extension 093 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_093"
    INDEX = 93

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility093.normalize_label(value).title()
class FinanceUtility094:
    """Utility extension 094 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_094"
    INDEX = 94

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility094.normalize_label(value).title()
class FinanceUtility095:
    """Utility extension 095 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_095"
    INDEX = 95

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility095.normalize_label(value).title()
class FinanceUtility096:
    """Utility extension 096 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_096"
    INDEX = 96

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility096.normalize_label(value).title()
class FinanceUtility097:
    """Utility extension 097 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_097"
    INDEX = 97

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility097.normalize_label(value).title()
class FinanceUtility098:
    """Utility extension 098 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_098"
    INDEX = 98

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility098.normalize_label(value).title()
class FinanceUtility099:
    """Utility extension 099 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_099"
    INDEX = 99

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility099.normalize_label(value).title()
class FinanceUtility100:
    """Utility extension 100 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_100"
    INDEX = 100

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility100.normalize_label(value).title()
class FinanceUtility101:
    """Utility extension 101 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_101"
    INDEX = 101

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility101.normalize_label(value).title()
class FinanceUtility102:
    """Utility extension 102 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_102"
    INDEX = 102

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility102.normalize_label(value).title()
class FinanceUtility103:
    """Utility extension 103 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_103"
    INDEX = 103

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility103.normalize_label(value).title()
class FinanceUtility104:
    """Utility extension 104 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_104"
    INDEX = 104

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility104.normalize_label(value).title()
class FinanceUtility105:
    """Utility extension 105 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_105"
    INDEX = 105

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility105.normalize_label(value).title()
class FinanceUtility106:
    """Utility extension 106 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_106"
    INDEX = 106

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility106.normalize_label(value).title()
class FinanceUtility107:
    """Utility extension 107 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_107"
    INDEX = 107

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility107.normalize_label(value).title()
class FinanceUtility108:
    """Utility extension 108 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_108"
    INDEX = 108

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility108.normalize_label(value).title()
class FinanceUtility109:
    """Utility extension 109 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_109"
    INDEX = 109

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility109.normalize_label(value).title()
class FinanceUtility110:
    """Utility extension 110 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_110"
    INDEX = 110

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility110.normalize_label(value).title()
class FinanceUtility111:
    """Utility extension 111 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_111"
    INDEX = 111

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility111.normalize_label(value).title()
class FinanceUtility112:
    """Utility extension 112 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_112"
    INDEX = 112

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility112.normalize_label(value).title()
class FinanceUtility113:
    """Utility extension 113 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_113"
    INDEX = 113

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility113.normalize_label(value).title()
class FinanceUtility114:
    """Utility extension 114 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_114"
    INDEX = 114

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility114.normalize_label(value).title()
class FinanceUtility115:
    """Utility extension 115 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_115"
    INDEX = 115

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility115.normalize_label(value).title()
class FinanceUtility116:
    """Utility extension 116 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_116"
    INDEX = 116

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility116.normalize_label(value).title()
class FinanceUtility117:
    """Utility extension 117 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_117"
    INDEX = 117

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility117.normalize_label(value).title()
class FinanceUtility118:
    """Utility extension 118 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_118"
    INDEX = 118

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility118.normalize_label(value).title()
class FinanceUtility119:
    """Utility extension 119 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_119"
    INDEX = 119

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility119.normalize_label(value).title()
class FinanceUtility120:
    """Utility extension 120 untuk pengembangan Mesin Pencatat Uang."""
    NAME = "finance_utility_120"
    INDEX = 120

    @staticmethod
    def normalize_label(value):
        """Normalisasi label tanpa mengubah makna data keuangan."""
        return " ".join(str(value or "").strip().split())

    @staticmethod
    def is_money(value):
        """Mengecek apakah nilai dapat dipahami sebagai nominal rupiah."""
        try:
            return parse_money(value) >= 0
        except Exception:
            return False

    @staticmethod
    def month(value=None):
        """Menghasilkan kunci bulan standar YYYY-MM."""
        return month_key(value)

    @staticmethod
    def today():
        """Menghasilkan tanggal hari ini dalam ISO."""
        return iso_today()

    @staticmethod
    def title(value):
        """Merapikan judul tampilan kecil."""
        return FinanceUtility120.normalize_label(value).title()
# ==============================================================================
# PUBLIC APPLICATION API
# ==============================================================================
class FinanceAPI:
    """API ringan agar business logic dapat dipakai ulang jika UI dipindahkan."""
    def __init__(self, path=DATA_FILE):
        self.store = FinanceStore(path)
        self.accounts = AccountService(self.store)
        self.categories = CategoryService(self.store)
        self.tx = TransactionService(self.store)
        self.budget = BudgetEngine(self.store)
        self.analytics = AnalyticsService(self.store)

    def add_income(self, category_id, amount, date_value=None, note="", account_id="cash"):
        return self.tx.add("income", category_id, amount, date_value=date_value, note=note, account_id=account_id)

    def add_expense(self, category_id, amount, date_value=None, note="", account_id="cash"):
        return self.tx.add("expense", category_id, amount, date_value=date_value, note=note, account_id=account_id)

    def transfer(self, source_id, target_id, amount, date_value=None, note=""):
        return self.accounts.transfer(source_id, target_id, amount, date_value=date_value, note=note)

    def balance(self):
        return self.analytics.balance()

    def safe_food_budget(self):
        return self.budget.safe_food_daily()

    def monthly_summary(self):
        return self.analytics.month_summary()

    def transactions(self):
        return self.tx.all()

    def account_balances(self):
        return self.accounts.balances()

    def categories_expense(self):
        return self.categories.expense_categories()

    def categories_income(self):
        return self.categories.income_categories()


# ==============================================================================
# CATATAN IMPLEMENTASI
# ==============================================================================
IMPLEMENTATION_NOTES = [
    "Aplikasi langsung membuka Dashboard tanpa autentikasi tambahan.",
    "Nama pengguna disimpan pada settings.profile.name dan digunakan untuk greeting.",
    "File utama otomatis bernama data_keuangan_kost.json.",
    "Setiap transaksi memanggil autosave sehingga tombol Save manual tidak diperlukan.",
    "Saldo dihitung dari saldo awal + pemasukan - pengeluaran.",
    "Anggaran bulanan dan dua-mingguan dihitung berdasarkan tanggal transaksi.",
    "Jatah makan aman menyisihkan kewajiban yang belum terpakai sebelum pembagian harian.",
    "Quick Add Pagi, Siang, dan Malam sepenuhnya dapat diubah melalui Pengaturan.",
    "Riwayat mendukung filter semua, hari ini, dua minggu, bulan ini, dan bulan lalu.",
    "Edit dan hapus transaksi mengubah perhitungan dashboard secara otomatis.",
    "Backup otomatis dan manual memakai salinan JSON, bukan database eksternal.",
    "Tidak ada seed transaksi palsu sehingga saldo awal aplikasi tetap bersih.",
    "Arsitektur service layer dipisahkan dari halaman Tkinter agar mudah dimigrasikan.",
    "Aset fiat dipisahkan per akun: Cash, DANA, GoPay, ShopeePay, BNI, dan akun tambahan.",
    "Pemasukan dan pengeluaran menyimpan account_id agar saldo setiap akun dapat dihitung otomatis.",
    "Transfer antar akun dibuat sebagai pasangan transaksi transfer dan tidak memengaruhi total kekayaan.",
]


# ==============================================================================
# ANDROID / KIVY UI
# ==============================================================================
# Port penuh lapisan antarmuka desktop ke Kivy. Business logic di atas sengaja
# dipertahankan dari sumber 6.378 baris; hanya komponen desktop yang diganti.
#
# Target: Android / layar sentuh
# Pembuat: Ali Fathoni
# ==============================================================================

try:
    from kivy.app import App
    from kivy.clock import Clock
    from kivy.metrics import dp, sp
    from kivy.core.window import Window
    from kivy.animation import Animation
    Window.softinput_mode = "resize"
    from kivy.graphics import Color, RoundedRectangle, Rectangle, Line, Ellipse
    from kivy.uix.widget import Widget
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
    from kivy.uix.label import Label
    from kivy.uix.button import Button
    from kivy.uix.textinput import TextInput
    from kivy.uix.spinner import Spinner
    from kivy.uix.popup import Popup
    from kivy.uix.progressbar import ProgressBar
    from kivy.uix.checkbox import CheckBox
    from kivy.uix.slider import Slider
    from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
    KIVY_OK = True
except Exception:
    KIVY_OK = False
    class _KivyStub:
        def __init__(self,*args,**kwargs): pass
        def __getattr__(self,name):
            return lambda *args,**kwargs: None
    App=BoxLayout=GridLayout=ScrollView=ScreenManager=Screen=FadeTransition=Label=Button=TextInput=Spinner=Popup=ProgressBar=CheckBox=Slider=TabbedPanel=TabbedPanelItem=Widget=_KivyStub
    class _WindowStub: clearcolor=None
    Window=_WindowStub()
    def dp(x): return x
    def sp(x): return x
    class _ClockStub:
        @staticmethod
        def schedule_once(*args,**kwargs): return None
    Clock=_ClockStub()
    class _PropStub: pass
    Color=RoundedRectangle=Rectangle=Line=_PropStub

# Android paths are assigned at runtime in MobileFinanceApp.
MOBILE_DATA_FILE = "data_keuangan_kost.json"
MOBILE_BACKUP_DIR = "backup_keuangan"
MOBILE_EXPORT_DIR = "export_keuangan"

from functools import partial

class KTheme:
    BG=(0.035,0.047,0.075,1)
    CARD=(0.065,0.082,0.125,1)
    CARD2=(0.090,0.112,0.170,1)
    PRIMARY=(0.22,0.48,0.98,1)
    PRIMARY2=(0.14,0.35,0.82,1)
    TEXT=(0.94,0.96,1,1)
    MUTED=(0.57,0.63,0.72,1)
    SUCCESS=(0.16,0.78,0.48,1)
    DANGER=(0.94,0.28,0.35,1)
    WARN=(1,0.63,0.18,1)
    FOOD=(1,0.42,0.16,1)
    BORDER=(0.14,0.17,0.24,1)
    WHITE=(1,1,1,1)

    LIGHT_BG=(0.96,0.97,0.99,1)
    LIGHT_CARD=(1,1,1,1)
    LIGHT_CARD2=(0.94,0.95,0.97,1)
    LIGHT_TEXT=(0.08,0.10,0.14,1)
    LIGHT_MUTED=(0.38,0.42,0.50,1)
    LIGHT_BORDER=(0.82,0.85,0.90,1)

def android_immersive():
    if os.environ.get("ANDROID_ARGUMENT") is None:
        return

    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        activity = PythonActivity.mActivity
        decor = activity.getWindow().getDecorView()

        flags = (
	    0x00000002 |  # HIDE_NAVIGATION
            0x00001000    # IMMERSIVE_STICKY
        )

        decor.setSystemUiVisibility(flags)
    except Exception as e:
        print("IMMERSIVE ERROR:", e)

def ui_icon(value=None, fallback="Ã¢â‚¬Â¢"):
    """Return a small, font-safe icon for desktop preview and Android builds.
    Avoids emoji glyphs that can render as missing-box characters on some devices.
    """
    text=str(value or "").strip()
    mapping={
        "Ã°Å¸ÂÅ“":"FOOD", "Ã°Å¸ÂÂ½":"MEAL", "Ã°Å¸â€˜â€º":"WALLET", "Ã°Å¸â€™Â°":"IN",
        "Ã°Å¸â€œÂ¦":"CAT", "Ã°Å¸ÂÂ·":"TAG", "Ã°Å¸â€™Â¾":"SAVE", "Ã¢â€ Â©":"BACK",
        "Ã°Å¸â€œÂ¤":"OUT", "Ã°Å¸â€œâ€ž":"DOC", "Ã°Å¸Â©Âº":"CHECK", "Ã¯Â¼â€¹":"+",
        "Ã¢Ë†â€™":"Ã¢Ë†â€™", "Ã¢â€¡â€ž":"Ã¢â€ â€", "Ã¢Å“Å½":"EDIT", "Ã¢Å’â€š":"HOME",
    }
    if text in mapping:
        return mapping[text]
    # Suppress common emoji presentation selectors / symbols if supplied by data.
    if any(ord(ch) > 0xFFFF for ch in text):
        return fallback
    return text[:6] if text else fallback

def money(v):
    return rp(v)

def make_label(text="", size=13, color=None, bold=False, halign="left"):
    w=Label(text=str(text),font_size=sp(size),color=color or KTheme.TEXT,
            bold=bold,halign=halign,valign="middle")
    w.bind(size=lambda obj, val: setattr(obj,"text_size",(obj.width,None)))
    return w

class KCard(BoxLayout):
    def __init__(self, **kwargs):
        orientation = kwargs.pop("orientation", "vertical")
        padding = kwargs.pop("padding", dp(14))
        spacing = kwargs.pop("spacing", dp(8))
        super().__init__(orientation=orientation, padding=padding, spacing=spacing, **kwargs)
        with self.canvas.before:
            Color(*KTheme.CARD)
            self.bg=RoundedRectangle(pos=self.pos,size=self.size,radius=[dp(16)])
        self.bind(pos=self._sync,size=self._sync)

    def _sync(self,*_):
        self.bg.pos = self.pos
        self.bg.size = self.size

class KButton(Button):
    def __init__(self, kind="primary", **kwargs):
        self.kind=kind
        super().__init__(**kwargs)
        self.background_normal=""
        self.background_down=""
        self.background_color=(0,0,0,0)
        self.color=KTheme.TEXT if self.kind=="ghost" else KTheme.WHITE
        self.bold=True
        self.font_size=kwargs.pop("font_size",sp(13))
        self.bind(pos=self._sync,size=self._sync)
        with self.canvas.before:
            self.bg_color = Color(*self._bg())
            self.rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(11)]
            )
    def _bg(self):
        return {"primary":KTheme.PRIMARY,"success":KTheme.SUCCESS,
                "danger":KTheme.DANGER,"warning":KTheme.WARN,
                "food":KTheme.FOOD,"ghost":KTheme.CARD2}.get(self.kind,KTheme.PRIMARY)
    def _sync(self,*_):
        self.rect.pos=self.pos; self.rect.size=self.size
    def on_state(self,*_):
        pass

class KInput(TextInput):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.disabled = False
        self.readonly = False
        self.multiline=False
        self.padding=[dp(10),dp(9)]
        self.font_size=sp(14)
        self.foreground_color=KTheme.TEXT
        self.background_color=KTheme.CARD2
        self.cursor_color=KTheme.PRIMARY

class KScroll(ScrollView):
    def __init__(self, **kwargs):
        super().__init__(
            do_scroll_x=False,
            bar_width=dp(0),
            scroll_type=["content"],
            effect_cls="ScrollEffect",
            **kwargs
        )

class KProgress(BoxLayout):
    def __init__(self, percent=0, color=None, **kwargs):
        super().__init__(orientation="horizontal",size_hint_y=None,height=dp(8),**kwargs)
        self.percent=max(0,min(100,float(percent)))
        with self.canvas.before:
            Color(*KTheme.BORDER)
            self.track=RoundedRectangle(pos=self.pos,size=self.size,radius=[dp(4)])
            Color(*(color or KTheme.PRIMARY))
            self.fill=RoundedRectangle(pos=self.pos,size=(0,self.height),radius=[dp(4)])
        self.bind(pos=self._sync,size=self._sync)
    def _sync(self,*_):
        self.track.pos=self.pos; self.track.size=self.size
        self.fill.pos=self.pos; self.fill.size=(self.width*self.percent/100,self.height)

class KTitle(BoxLayout):
    def __init__(self,title="",subtitle="",**kwargs):
        super().__init__(orientation="vertical",size_hint_y=None,height=dp(72),spacing=dp(2),**kwargs)
        self.add_widget(make_label(title,21,KTheme.TEXT,True))
        self.add_widget(make_label(subtitle,10.5,KTheme.MUTED))

class Field(BoxLayout):
    def __init__(self,label="",value="",password=False,**kwargs):
        super().__init__(orientation="vertical",size_hint_y=None,height=dp(72),spacing=dp(5),**kwargs)
        self.add_widget(make_label(label,11,KTheme.MUTED,True))
        self.input=KInput(text=str(value))
        if password: self.input.password=True
        self.add_widget(self.input)

class SelectField(BoxLayout):
    def __init__(self,label="",values=None,value=None,**kwargs):
        super().__init__(orientation="vertical",size_hint_y=None,height=dp(72),spacing=dp(5),**kwargs)
        self.add_widget(make_label(label,11,KTheme.MUTED,True))
        self.spinner=Spinner(text=value or ((values or [""])[0]),values=values or [""],
                             background_color=KTheme.CARD2,color=KTheme.TEXT)
        self.add_widget(self.spinner)

class FormPopup(Popup):
    def __init__(self,title="Form",content=None,**kwargs):
        super().__init__(title=title,content=content or BoxLayout(),size_hint=(.94,.88),
                         separator_color=KTheme.PRIMARY,background_color=KTheme.CARD,**kwargs)

class TransactionForm(BoxLayout):
    def __init__(self,app,kind="expense",tx=None,quick_label="",**kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(10),
            **kwargs
        )
        self.app=app; self.kind=kind; self.tx=tx
        cats=app.categories.expense_categories() if kind=="expense" else app.categories.income_categories()
        accounts=app.accounts.active()
        self.cat_ids=[c["id"] for c in cats]
        self.account_ids=[a["id"] for a in accounts]
        self.f_amount=Field("Nominal",parse_money(tx.get("amount",0)) if tx else "")
        self.f_cat=SelectField("Kategori",[c["name"] for c in cats] or ["Lainnya"],
                               app.categories.name(tx.get("category_id",""),kind) if tx else None)
        self.f_account=SelectField("Akun",[a["name"] for a in accounts] or ["Cash"],
                                   app.accounts.name(tx.get("account_id","cash")) if tx else None)
        self.f_date=Field("Tanggal (YYYY-MM-DD)",tx.get("date",iso_today()) if tx else iso_today())
        self.f_time=Field("Waktu (HH:MM)",tx.get("time","") if tx else dt.datetime.now().strftime("%H:%M"))
        self.f_note=Field("Catatan",tx.get("note","") if tx else "")
        for x in (self.f_amount,self.f_cat,self.f_account,self.f_date,self.f_time,self.f_note): self.add_widget(x)
        row=BoxLayout(
            size_hint_y=None,
            height=dp(52),
            spacing=dp(10)
        )
        row.add_widget(
            KButton(
                text="Batal",
                kind="ghost",
                size_hint_y=None,
                height=dp(52),
                on_release=lambda *_: self.app.close_popup()
            )
        )

        row.add_widget(
            KButton(
                text="Simpan",
                size_hint_y=None,
                height=dp(52),
                on_release=self.save
            )
        )
        self.add_widget(row)
    def save(self,*_):
        try:
            amount=parse_money(self.f_amount.input.text)
            if amount<=0: raise ValueError("Nominal harus lebih dari 0.")
            cat_index=max(0,self.cat_ids.index(next((c["id"] for c in (self.app.categories.expense_categories() if self.kind=="expense" else self.app.categories.income_categories()) if c["name"]==self.f_cat.spinner.text),self.cat_ids[0] if self.cat_ids else ""))) if self.cat_ids else 0
            cid=self.cat_ids[cat_index] if self.cat_ids else ("other_expense" if self.kind=="expense" else "salary")
            aid=self.account_ids[next((i for i,a in enumerate(self.app.accounts.active()) if a["name"]==self.f_account.spinner.text),0)] if self.account_ids else "cash"
            vals=dict(kind=self.kind,category_id=cid,amount=amount,date_value=self.f_date.input.text,
                      time_value=self.f_time.input.text,note=self.f_note.input.text,account_id=aid)
            if self.tx:
                self.app.tx.update(self.tx["id"],**vals)
            else:
                self.app.tx.add(**vals)
            self.app.close_popup(); self.app.refresh_all()
        except Exception as e: self.app.alert("Gagal menyimpan",str(e))

class QuickMealForm(BoxLayout):
    def __init__(self,app,label,**kwargs):
        super().__init__(orientation="vertical",padding=dp(14),spacing=dp(8),**kwargs)
        self.app=app; self.label_name=label
        self.amount=Field("Nominal",app.store.settings["quick_meals"].get(label,0))
        self.note=Field("Catatan",f"Makan {label}")
        self.add_widget(self.amount)
        self.add_widget(self.note)

        buttons=BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        buttons.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            on_release=lambda *_: self.app.close_popup()
        ))

        buttons.add_widget(KButton(
            text=f"Catat {label}",
            kind="food",
            on_release=self.save
        ))

        self.add_widget(buttons)
    def save(self,*_):
        try:
            a=parse_money(self.amount.input.text)
            self.app.tx.add("expense","makan",a,date_value=iso_today(),
                            note=self.note.input.text,quick_label=self.label_name,account_id="cash")
            self.app.close_popup(); self.app.refresh_all()
        except Exception as e: self.app.alert("Gagal",str(e))

class TransferForm(BoxLayout):
    def __init__(self,app,**kwargs):
        super().__init__(orientation="vertical",padding=dp(12),spacing=dp(7),**kwargs)
        self.app=app; accounts=app.accounts.active()
        self.accounts=accounts
        names=[a["name"] for a in accounts]
        self.src=SelectField("Dari",names,names[0] if names else "Cash")
        self.dst=SelectField("Ke",names,names[1] if len(names)>1 else (names[0] if names else "Cash"))
        self.amount=Field("Nominal","")
        self.date=Field("Tanggal",iso_today())
        self.note=Field("Catatan","Transfer")
        for w in (self.src,self.dst,self.amount,self.date,self.note):
            self.add_widget(w)

        buttons = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(52),
            spacing=dp(8)
            )

        buttons.add_widget(
            KButton(
                text="Kembali",
                kind="ghost",
                size_hint_y=None,
                height=dp(52),
                on_release=lambda *_: self.app.close_popup()
            )
        )

        buttons.add_widget(
            KButton(
                text="Pindahkan",
                kind="primary",
                size_hint_y=None,
                height=dp(52),
                on_release=self.save
            )
        )

        self.add_widget(buttons)

    def save(self,*_):
        try:
            s=next(a["id"] for a in self.accounts if a["name"]==self.src.spinner.text)
            d=next(a["id"] for a in self.accounts if a["name"]==self.dst.spinner.text)
            if s==d: raise ValueError("Akun sumber dan tujuan harus berbeda.")
            self.app.accounts.transfer(
                s,
                d,
                parse_money(self.amount.input.text),
                self.date.input.text,
                note=self.note.input.text
            )
            self.app.close_popup(); self.app.refresh_all()
        except Exception as e: self.app.alert("Gagal transfer",str(e))

class AccountForm(BoxLayout):
    def __init__(self,app,account=None,**kwargs):
        super().__init__(orientation="vertical",padding=dp(12),spacing=dp(7),**kwargs)
        self.app=app; self.account=account
        self.name=Field("Nama",account.get("name","") if account else "")
        self.typ=SelectField("Jenis",["cash","ewallet","bank","other"],account.get("type","other") if account else "other")
        self.opening=Field("Saldo awal",account.get("opening_balance",0) if account else 0)
        for w in (self.name,self.typ,self.opening): self.add_widget(w)
        buttons = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        buttons.add_widget(KButton(
            text="Batal",
            kind="ghost",
            on_release=lambda *_: self.app.close_popup()
        ))

        buttons.add_widget(KButton(
            text="Simpan",
            kind="primary",
            on_release=self.save
        ))

        self.add_widget(buttons)
    def save(self,*_):
        try:
            if self.account:
                self.app.accounts.update(
                    self.account["id"],
                    self.name.input.text,
                    "",
                    self.typ.spinner.text,
                    parse_money(self.opening.input.text)
                )
            else:
                self.app.accounts.add(
                    self.name.input.text,
                    account_type=self.typ.spinner.text,
                    opening_balance=parse_money(self.opening.input.text)
                )

            # Tutup form akun yang sedang terbuka
            if hasattr(self.app, "popup") and self.app.popup:
                self.app.popup.dismiss()

            # Jangan kembalikan popup lama dari stack
            self.app.popup_stack = []
            self.app.popup = None

            self.app.refresh_all()

            # Buat ulang daftar akun agar data langsung terlihat
            self.app.popup_form(
                "Kelola akun",
                AccountsPopup(self.app),
                .88
            )

        except Exception as e:
            self.app.alert("Gagal",str(e))


class CategoryForm(BoxLayout):
    def __init__(self, app, kind="expense", category=None, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10),
            **kwargs
        )
        self.app = app
        self.kind = kind
        self.category = category

        self.name = Field("Nama", category.get("name", "") if category else "")
        self.icon = Field("Ikon", category.get("icon", "ðŸ“¦") if category else "ðŸ“¦")
        self.period = SelectField(
            "Periode",
            ["monthly", "biweekly", "daily"],
            category.get("period", "monthly") if category else "monthly"
        )
        self.budget = Field("Anggaran", category.get("budget", 0) if category else 0)

        for w in (self.name, self.icon, self.period, self.budget):
            self.add_widget(w)

        buttons = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(10)
        )
        buttons.add_widget(KButton(
            text="Batal",
            kind="ghost",
            on_release=lambda *_: self.app.close_popup()
        ))
        buttons.add_widget(KButton(
            text="Simpan",
            kind="primary",
            on_release=self.save
        ))
        self.add_widget(buttons)

    def save(self, *_):
        try:
            if self.kind == "expense":
                if self.category:
                    self.app.categories.update_expense(
                        self.category["id"],
                        self.name.input.text,
                        self.icon.input.text,
                        self.period.spinner.text,
                        parse_money(self.budget.input.text),
                        self.category.get("active", True)
                    )
                else:
                    self.app.categories.add_expense(
                        self.name.input.text,
                        self.icon.input.text,
                        self.period.spinner.text,
                        parse_money(self.budget.input.text)
                    )
            else:
                if self.category:
                    self.app.categories.update_income(
                        self.category["id"],
                        self.name.input.text,
                        self.icon.input.text,
                        self.category.get("active", True)
                    )
                else:
                    self.app.categories.add_income(
                        self.name.input.text,
                        self.icon.input.text
                    )

            self.app.close_popup()
            self.app.refresh_all()
        except Exception as e:
            self.app.alert("Gagal", str(e))

class ConfirmAccountDeleteForm(BoxLayout):
    def __init__(self, app, account, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10),
            **kwargs
        )

        self.app = app
        self.account = account

        self.add_widget(make_label(
            f'Nonaktifkan akun "{account["name"]}"?',
            14,
            KTheme.TEXT,
            True
        ))

        self.add_widget(make_label(
            "Transaksi lama akun ini tetap disimpan.",
            11,
            KTheme.MUTED
        ))

        buttons = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        buttons.add_widget(KButton(
            text="Batal",
            kind="ghost",
            on_release=lambda *_: self.app.close_popup()
        ))

        buttons.add_widget(KButton(
            text="Ya, Hapus",
            kind="danger",
            on_release=self.confirm
        ))

        self.add_widget(buttons)

    def confirm(self, *_):
        try:
            self.app.accounts.deactivate(self.account["id"])

            if hasattr(self.app, "popup") and self.app.popup:
                self.app.popup.dismiss()

            self.app.popup_stack = []
            self.app.popup = None

            self.app.refresh_all()

            self.app.popup_form(
                "Kelola akun",
                AccountsPopup(self.app),
                .88
            )

        except Exception as e:
            self.app.alert("Gagal", str(e))

class ConfirmResetForm(BoxLayout):
    def __init__(self,app,**kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10),
            **kwargs
        )
        self.app=app

        self.add_widget(make_label(
            "Semua transaksi pengeluaran akan dihapus.",
            14,
            KTheme.TEXT,
            True
        ))

        self.add_widget(make_label(
            "Transaksi pemasukan tidak akan ikut terhapus.",
            11,
            KTheme.MUTED
        ))

        buttons=BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        buttons.add_widget(KButton(
            text="Batal",
            kind="ghost",
            on_release=lambda *_:self.app.close_popup()
        ))

        buttons.add_widget(KButton(
            text="Ya, Reset",
            kind="danger",
            on_release=self.confirm
        ))

        self.add_widget(buttons)

    def confirm(self,*_):
        try:
            before=len(self.app.store.transactions)

            self.app.store.transactions=[
                x for x in self.app.store.transactions
                if x.get("type")!="expense"
            ]

            deleted=before-len(self.app.store.transactions)

            self.app.store.autosave(
                "RESET_EXPENSES",
                deleted
            )

            if hasattr(self.app, "popup") and self.app.popup:
                self.app.popup.dismiss()

            self.app.popup_stack = []
            self.app.popup = None

            self.app.refresh_all()

            self.app.alert(
                "Reset pengeluaran",
                f"{deleted} transaksi pengeluaran berhasil dihapus."
            )

        except Exception as e:
            self.app.alert("Gagal reset pengeluaran",str(e))

class BudgetEditorForm(BoxLayout):
    def __init__(self,app,**kwargs):
        super().__init__(orientation="vertical",padding=dp(12),spacing=dp(7),**kwargs)
        self.app=app
        self.fields=[]

        for c in app.categories.expense_categories():
            f=Field(c["name"],c.get("budget",0))
            self.fields.append((c,f))
            self.add_widget(f)

        buttons = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(52),
            spacing=dp(8)
        )

        buttons.add_widget(
            KButton(
                text="Batal",
                kind="ghost",
                on_release=lambda *_: self.app.close_popup()
            )
        )

        buttons.add_widget(
            KButton(
                text="Simpan semua anggaran",
                on_release=self.save
            )
        )

        self.add_widget(buttons)
    def save(self,*_):
        try:
            for c,f in self.fields:
                self.app.categories.set_budget(c["id"],parse_money(f.input.text),c.get("period","monthly"))
            self.app.close_popup(); self.app.refresh_all()
        except Exception as e: self.app.alert("Gagal",str(e))

class RestoreForm(BoxLayout):
    def __init__(self,app,**kwargs):
        super().__init__(orientation="vertical",padding=dp(12),spacing=dp(7),**kwargs)
        self.app=app
        backups=app.backup.list_backups()
        self.names=[os.path.basename(x) for x in backups]
        self.paths=backups
        self.sel=SelectField("Backup",self.names or ["Belum ada backup"],self.names[0] if self.names else "Belum ada backup")
        self.add_widget(self.sel)
        self.add_widget(KButton(text="Restore",kind="warning",on_release=self.restore))
    def restore(self,*_):
        try:
            if not self.paths: raise ValueError("Belum ada backup.")
            p=self.paths[self.names.index(self.sel.spinner.text)]
            self.app.backup.restore(p); self.app.close_popup(); self.app.reload_store()
        except Exception as e: self.app.alert("Restore gagal",str(e))

class TextPopup(BoxLayout):
    def __init__(self, text, app=None, title="Informasi", **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(8),
            **kwargs
        )
        self.app = app
        self.add_widget(KScrollLabel(text))
        self.add_widget(
            KButton(
                text="Tutup",
                kind="ghost",
                size_hint_y=None,
                height=dp(48),
                on_release=self.close
            )
        )

    def close(self, *_):
        if self.app:
            self.app.close_popup()

class KScrollLabel(KScroll):
    def __init__(self,text="",**kwargs):
        super().__init__(**kwargs)
        self.lab=make_label(text,12,KTheme.TEXT)
        self.lab.size_hint_y=None
        self.lab.text_size=(None,None)
        self.lab.bind(texture_size=lambda o,s:setattr(o,"size",s))
        self.add_widget(self.lab)

class PageBase(Screen):
    key=""
    def __init__(self,app,**kwargs):
        super().__init__(**kwargs); self.app=app
    def body(self,title,subtitle=""):
        root=BoxLayout(orientation="vertical",padding=[dp(12),dp(8),dp(12),dp(6)],spacing=dp(10))
        root.add_widget(KTitle(title,subtitle))
        sc=KScroll()
        box=BoxLayout(orientation="vertical",spacing=dp(12),size_hint_y=None,padding=[0,0,0,dp(24)])
        box.bind(minimum_height=box.setter("height"))
        sc.add_widget(box); root.add_widget(sc)
        return root,box

class DashboardPage(PageBase):
    key="dashboard"
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        root,box=self.body(
            "Dashboard",
            "Ringkasan kondisi keuanganmu hari ini."
        )

        # ===== AKSI UTAMA =====
        actions=BoxLayout(
            size_hint_y=None,
            height=dp(46),
            spacing=dp(8)
        )

        actions.add_widget(KButton(
            text="+ Transaksi",
            kind="primary",
            on_release=lambda *_:self.app.open_tx("expense")
        ))

        actions.add_widget(KButton(
            text="Transfer",
            kind="ghost",
            on_release=lambda *_:self.app.open_transfer()
        ))

        box.add_widget(actions)

        # ===== BANNER SELAMAT DATANG =====
        name=self.app.store.settings.get(
            "profile",{}
        ).get("name","").strip() or "Teman"

        welcome=KCard(
            size_hint_y=None,
            height=dp(82),
            padding=[dp(16),dp(12)],
            spacing=dp(3)
        )

        welcome.add_widget(make_label(
            f"Selamat datang, {name}",
            18,
            KTheme.TEXT,
            True
        ))

        welcome.add_widget(make_label(
            "Kelola uang dengan rapi, sederhana, dan aman.",
            10.5,
            KTheme.MUTED
        ))

        welcome.add_widget(make_label(
            "PERSONAL FINANCE - Developed by Ali Fathoni",
            9,
            KTheme.PRIMARY,
            True
        ))

        box.add_widget(welcome)

        # ===== RINGKASAN KEUANGAN =====
        s=self.app.analytics.month_summary()

        # ===== SALDO UTAMA =====
        total_balance=sum(
            self.app.accounts.balance(a["id"])
            for a in self.app.accounts.active()
        )

        saldo_card=KCard(
            size_hint_y=None,
            height=dp(122),
            padding=[dp(18),dp(14)],
            spacing=dp(4)
        )

        saldo_card.add_widget(make_label(
            "SALDO UTAMA",
            10,
            KTheme.MUTED,
            True
        ))

        saldo_card.add_widget(make_label(
            money(total_balance),
            30,
            KTheme.TEXT,
            True
        ))

        saldo_card.add_widget(make_label(
            "Total saldo seluruh akun aktif",
            10,
            KTheme.MUTED
        ))

        box.add_widget(saldo_card)

        # ===== RINGKASAN BULANAN =====
        stats=GridLayout(
            cols=3,
            spacing=dp(7),
            size_hint_y=None,
            height=dp(76)
        )

        self.summary_period = getattr(
            self, "summary_period", {}
        )
        for _kind in ("income", "expense"):
            self.summary_period.setdefault(_kind, "Bulan Ini")

        def period_total(tx_kind, period):
            today = dt.date.today()
            total = 0
            for tx in self.app.tx.all():
                if tx.get("type") != tx_kind:
                    continue
                try:
                    tx_date = parse_date(tx["date"])
                except Exception:
                    continue

                if period == "Hari Ini" and tx_date != today:
                    continue
                if period == "Minggu Ini":
                    week_start = today - dt.timedelta(days=today.weekday())
                    if not (week_start <= tx_date <= today):
                        continue
                if period == "Bulan Ini" and month_key(tx_date) != month_key(today):
                    continue

                total += safe_int(tx.get("amount", 0))
            return total

        def choose_period(tx_kind):
            choices = ["Hari Ini", "Minggu Ini", "Bulan Ini"]
            current = self.summary_period[tx_kind]
            content = BoxLayout(
                orientation="vertical",
                spacing=dp(8),
                padding=dp(12)
            )
            for choice in choices:
                content.add_widget(KButton(
                    text=choice,
                    size_hint_y=None,
                    height=dp(44),
                    on_release=lambda *_, value=choice:
                        select_period(value)
                ))

            popup = Popup(
                title="Periode " + (
                    "Pemasukan" if tx_kind == "income"
                    else "Pengeluaran"
                ),
                content=content,
                size_hint=(0.8, None),
                height=dp(250),
                auto_dismiss=True
            )

            def select_period(value):
                self.summary_period[tx_kind] = value
                popup.dismiss()
                self.refresh()

            popup.open()

        data=[
            (
                "PEMASUKAN " + self.summary_period["income"].upper(),
                period_total("income", self.summary_period["income"]),
                KTheme.SUCCESS,
                "income"
            ),
            (
                "PENGELUARAN " + self.summary_period["expense"].upper(),
                period_total("expense", self.summary_period["expense"]),
                KTheme.DANGER,
                "expense"
            ),
            ("SELISIH", s["net"], KTheme.WARN, None)
        ]

        for title,val,color,tx_kind in data:
            card=KCard(
                size_hint_y=None,
                height=dp(76),
                padding=[dp(10),dp(9)],
                spacing=dp(3)
            )

            card.add_widget(make_label(
                title + (
                    "  â–¾" if tx_kind else ""
                ),
                8.5,
                KTheme.MUTED,
                True
            ))

            card.add_widget(make_label(
                money(val),
                14,
                color,
                True
            ))

            if tx_kind:
                from kivy.uix.behaviors import ButtonBehavior

                class ClickableSummaryCard(ButtonBehavior, KCard):
                    pass

                clickable = ClickableSummaryCard(
                    size_hint_y=None,
                    height=dp(76),
                    padding=[dp(10), dp(9)],
                    spacing=dp(3)
                )
                clickable.add_widget(make_label(
                    title,
                    8.5,
                    KTheme.MUTED,
                    True
                ))
                clickable.add_widget(make_label(
                    money(val),
                    14,
                    color,
                    True
                ))
                clickable.bind(
                    on_release=lambda *_,
                    kind=tx_kind: choose_period(kind)
                )
                card = clickable

            stats.add_widget(card)

        box.add_widget(stats)

        # ===== MAKSIMAL PENGELUARAN HARI INI =====
        allocation = self.app.budget.monthly_allocation_status()

        food_card=KCard(
            size_hint_y=None,
            height=dp(92),
            padding=[dp(14),dp(10)]
        )

        food_top=BoxLayout(
            size_hint_y=None,
            height=dp(22)
        )

        food_top.add_widget(make_label(
            "MAKSIMAL PENGELUARAN HARI INI",
            9.5,
            KTheme.MUTED,
            True
        ))

        food_top.add_widget(make_label(
            "ALOKASI",
            9,
            KTheme.FOOD,
            True,
            halign="right"
        ))

        food_card.add_widget(food_top)

        food_card.add_widget(make_label(
            money(allocation.get("safe",0)),
            21,
            KTheme.FOOD,
            True
        ))

        food_card.add_widget(make_label(
            (f"Sisa {allocation.get('remaining_days',0)} hari - "
             f"Anggaran tersisa {money(allocation.get('remaining',0))}"
             if allocation.get("configured") else "Atur uang bulanan dan tabungan di menu Lainnya"),
            9.5,
            KTheme.MUTED
        ))

        box.add_widget(food_card)

        # ===== SALDO PER AKUN =====
        box.add_widget(make_label(
            "Saldo per akun",
            15,
            KTheme.TEXT,
            True
        ))

        accounts=self.app.accounts.active()

        account_grid=GridLayout(
            cols=2,
            spacing=dp(7),
            size_hint_y=None,
            height=max(dp(70),dp(72)*((len(accounts)+1)//2))
        )

        for a in accounts:
            card=KCard(
                size_hint_y=None,
                height=dp(64),
                orientation="vertical",
                padding=[dp(11),dp(8)],
                spacing=dp(2)
            )

            top=BoxLayout(
                size_hint_y=None,
                height=dp(22)
            )

            top.add_widget(make_label(
                a["name"].upper()[:8],
                9,
                KTheme.PRIMARY,
                True
            ))

            top.add_widget(make_label(
                a["name"],
                10.5,
                KTheme.TEXT,
                True
            ))

            card.add_widget(top)

            card.add_widget(make_label(
                money(self.app.accounts.balance(a["id"])),
                13,
                KTheme.SUCCESS,
                True
            ))

            account_grid.add_widget(card)

        box.add_widget(account_grid)

        # ===== PENGATURAN =====
        settings_btn=KButton(
            text="Pengaturan",
            kind="ghost",
            size_hint_y=None,
            height=dp(42),
            on_release=lambda *_:self.app.navigate("settings")
        )
        box.add_widget(settings_btn)

        # ===== AKSI CEPAT =====
        box.add_widget(make_label(
            "Aksi cepat",
            15,
            KTheme.TEXT,
            True
        ))

        quick=GridLayout(
            cols=3,
            spacing=dp(8),
            size_hint_y=None,
            height=dp(104)
        )

        quick.add_widget(KButton(
            text="Pemasukan",
            kind="success",
            font_size=sp(11),
            on_release=lambda *_:self.app.open_tx("income")
        ))

        quick.add_widget(KButton(
            text="Lainnya",
            kind="ghost",
            font_size=sp(11),
            on_release=lambda *_:self.app.navigate("more")
        ))

        quick.add_widget(KButton(
            text="Pengeluaran",
            kind="danger",
            font_size=sp(11),
            on_release=lambda *_:self.app.open_tx("expense")
        ))

        quick.add_widget(KButton(
            text="Transfer",
            kind="ghost",
            font_size=sp(11),
            on_release=lambda *_:self.app.open_transfer()
        ))

        quick.add_widget(KButton(
            text="Makan Pagi",
            kind="food",
            font_size=sp(11),
            on_release=lambda *_:self.app.quick_meal("Pagi")
        ))

        quick.add_widget(KButton(
            text="Makan Malam",
            kind="food",
            font_size=sp(11),
            on_release=lambda *_:self.app.quick_meal("Malam")
        ))

        box.add_widget(quick)

        self.clear_widgets()
        self.add_widget(root)

class TransactionPage(PageBase):
    def __init__(self,app,kind,**kwargs):
        super().__init__(app,**kwargs); self.kind=kind
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        title="Uang Masuk" if self.kind=="income" else "Uang Keluar"
        root,box=self.body(title,"Tambah, edit, hapus, dan lihat transaksi")
        top=BoxLayout(size_hint_y=None,height=dp(48),spacing=dp(8))
        top.add_widget(KButton(text="Ã¯Â¼â€¹ Tambah",kind="success" if self.kind=="income" else "danger",on_release=lambda *_:self.app.open_tx(self.kind)))
        top.add_widget(KButton(text="Ã¢â€ Â» Refresh",kind="ghost",on_release=lambda *_:self.refresh()))
        box.add_widget(top)
        rows=self.app.tx.filter(period="all",kind=self.kind)
        if not rows: box.add_widget(make_label("Belum ada transaksi.",14,KTheme.MUTED))
        for tx in rows[:200]:
            c=KCard(size_hint_y=None,height=dp(86),orientation="vertical")
            top2=BoxLayout(size_hint_y=None,height=dp(30))
            top2.add_widget(make_label(self.app.categories.name(tx["category_id"],self.kind),13,KTheme.TEXT,True))
            top2.add_widget(make_label(("+" if self.kind=="income" else "-")+money(tx["amount"]),14,KTheme.SUCCESS if self.kind=="income" else KTheme.DANGER,True,halign="right"))
            c.add_widget(top2)
            c.add_widget(make_label(f'{tx.get("date","")} Ã¢â‚¬Â¢ {tx.get("time","")} Ã¢â‚¬Â¢ {tx.get("note","") or "-"} Ã¢â‚¬Â¢ {self.app.accounts.name(tx.get("account_id","cash"))}',10,KTheme.MUTED))
            actions=BoxLayout(size_hint_y=None,height=dp(34),spacing=dp(5))
            actions.add_widget(KButton(text="Edit", kind="ghost", on_release=lambda *_ , kind=self.kind, item=tx: self.app.open_tx(kind, item)))
            actions.add_widget(KButton(
                text="Hapus",
                kind="danger",
                on_release=lambda *_ , txid=tx["id"]: self.app.delete_tx(txid)
            ))
            c.add_widget(actions); box.add_widget(c)

class FoodPage(PageBase):
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        root,box=self.body("Jatah Makan","Perhitungan jatah makan aman dan Quick Add")
        safe=self.app.budget.safe_food_daily()["safe"]
        c=KCard(size_hint_y=None,height=dp(118))
        c.add_widget(make_label("Jatah makan aman per hari",12,KTheme.MUTED,True))
        c.add_widget(make_label(money(safe),28,KTheme.FOOD,True))
        c.add_widget(make_label("Sisa hari ini: "+money(max(0,safe-self.app.analytics.food_analysis().get("today",0))),11,KTheme.MUTED))
        box.add_widget(c)
        for meal in ["Pagi","Siang","Malam"]:
            val=self.app.store.settings["quick_meals"].get(meal,0)
            row=KCard(size_hint_y=None,height=dp(70),orientation="horizontal")
            row.add_widget(make_label(f"MEAL  {meal}",14,KTheme.TEXT,True))
            row.add_widget(make_label(money(val),12,KTheme.MUTED))
            row.add_widget(KButton(
            text="Catat",
            kind="food",
            size_hint_x=None,
            width=dp(110),
            size_hint_y=None,
            height=dp(44),
            on_release=lambda *_ , meal=meal: self.app.quick_meal(meal)
        ))
            box.add_widget(row)
        fa=self.app.analytics.food_analysis()
        c=KCard(size_hint_y=None,height=dp(150))
        c.add_widget(make_label("Analisis makan bulan ini",15,KTheme.TEXT,True))
        c.add_widget(make_label(f'Total: {money(fa["total"])}',12))
        c.add_widget(make_label(f'Menurut jatah: {money(fa.get("budget",0))}',12))
        c.add_widget(make_label(f'Hari tercatat: {fa.get("days",0)}',12,KTheme.MUTED))
        c.add_widget(make_label(f'Rata-rata: {money(fa.get("average",0))}',12,KTheme.MUTED))
        box.add_widget(c)
        self.clear_widgets(); self.add_widget(root)

class BudgetPage(PageBase):
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        root,box=self.body("Anggaran","Bulanan dan dua-mingguan berdasarkan kategori")
        box.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(42),
            on_release=lambda *_:self.app.navigate("dashboard")
        ))
        box.add_widget(KButton(
            text="Edit semua anggaran",
            kind="primary",
            size_hint_y=None,
            height=dp(48),
            on_release=lambda *_: self.app.open_budget_editor()
        ))
        for b in self.app.budget.summary():
            c=KCard(size_hint_y=None,height=dp(105))
            c.add_widget(make_label(b["name"],14,KTheme.TEXT,True))
            c.add_widget(make_label(f'{money(b["spent"])} / {money(b["budget"])}',12,KTheme.MUTED))
            c.add_widget(KProgress(b["percent"],KTheme.DANGER if b["percent"]>=100 else KTheme.WARN if b["percent"]>=80 else KTheme.SUCCESS))
            c.add_widget(make_label(b["status"],10,KTheme.MUTED))
            box.add_widget(c)
        self.clear_widgets(); self.add_widget(root)

class BarChart(Widget):
    def __init__(self, data=None, **kwargs):
        super().__init__(**kwargs)
        self.data = data or []
        self.bind(pos=self._draw, size=self._draw)
        Clock.schedule_once(self._draw, 0)

    def _draw(self, *_):
        self.canvas.clear()

        if not self.data:
            return

        max_value = max(value for _, value in self.data)
        if max_value <= 0:
            max_value = 1

        row_height = dp(42)
        left = dp(160)
        right = dp(70)

        with self.canvas:
            for index, (name, value) in enumerate(self.data):
                y = self.y + self.height - ((index + 1) * row_height)

                bar_width = (
                    self.width - left - right
                ) * (value / max_value)

                # Latar batang
                Color(*KTheme.BORDER)
                RoundedRectangle(
                    pos=(
                        self.x + left,
                        y + dp(12)
                    ),
                    size=(
                        max(dp(4), self.width - left - right),
                        dp(16)
                    ),
                    radius=[dp(8)]
                )

                # Nilai batang
                Color(*KTheme.PRIMARY)
                RoundedRectangle(
                    pos=(
                        self.x + left,
                        y + dp(12)
                    ),
                    size=(
                        max(dp(4), bar_width),
                        dp(16)
                    ),
                    radius=[dp(8)]
                )

        # Label dibuat sebagai widget
        self.clear_widgets()

        for index, (name, value) in enumerate(self.data):
            y = self.height - ((index + 1) * row_height)

            label = make_label(
                f"{name} - {money(value)}",
                9,
                KTheme.MUTED
            )

            label.size_hint = (None, None)
            label.size = (
                dp(155),
                dp(30)
            )

            label.pos = (
                self.x + dp(10),
                self.y + y + dp(4)
            )

            self.add_widget(label)

class LineChart(Widget):
    def __init__(self, data=None, **kwargs):
        super().__init__(**kwargs)
        self.data = data or []
        self.bind(pos=self._draw, size=self._draw)
        Clock.schedule_once(self._draw, 0)

    def _draw(self, *_):
        self.canvas.clear()

        if not self.data:
            return

        values = [value for _, value in self.data]

        max_value = max(values or [1])
        max_value = max(max_value, 1)

        left = dp(78)
        right = dp(20)
        bottom = dp(20)
        top = dp(20)

        chart_w = max(
            dp(1),
            self.width - left - right
        )

        chart_h = max(
            dp(1),
            self.height - top - bottom
        )

        points = []

        for index, value in enumerate(values):
            x = (
                self.x
                + left
                + chart_w * index / max(1, len(values) - 1)
            )

            y = (
                self.y
                + bottom
                + chart_h * value / max_value
            )

            points.extend([x, y])

        with self.canvas:

            # Garis bantu horizontal untuk skala nominal sumbu Y
            for tick in range(5):
                tick_y = self.y + bottom + chart_h * tick / 4
                Color(*KTheme.BORDER)
                Line(
                    points=[
                        self.x + left,
                        tick_y,
                        self.x + self.width - right,
                        tick_y
                    ],
                    width=1
                )

            # Garis dasar
            Color(*KTheme.BORDER)

            Line(
                points=[
                    self.x + left,
                    self.y + bottom,
                    self.right - right,
                    self.y + bottom
                ],
                width=1
            )

            # Garis grafik
            Color(*KTheme.FOOD)

            if len(points) >= 4:
                Line(
                    points=points,
                    width=dp(2.5)
                )

            # Titik data
            for i in range(0, len(points), 2):
                x = points[i]
                y = points[i + 1]

                Color(*KTheme.FOOD)

                Ellipse(
                    pos=(
                        x - dp(4),
                        y - dp(4)
                    ),
                    size=(
                        dp(8),
                        dp(8)
                    )
                )

        self.clear_widgets()

        # Label nominal sumbu Y
        for tick in range(5):
            amount = max_value * tick / 4
            if amount >= 1_000_000:
                amount_text = f"{amount / 1_000_000:g} jt"
            elif amount >= 1_000:
                amount_text = f"{amount / 1_000:g} rb"
            else:
                amount_text = f"{amount:,.0f}".replace(",", ".")

            tick_y = self.y + bottom + chart_h * tick / 4
            label = make_label(
                amount_text,
                9,
                KTheme.MUTED,
                halign="right"
            )
            label.size_hint = (None, None)
            label.size = (dp(68), dp(18))
            label.pos = (
                self.x,
                tick_y - dp(9)
            )
            self.add_widget(label)

        for index, (day, value) in enumerate(self.data):
            if index % 2 != 0 and index != len(self.data) - 1:
                continue

            x = (
                self.x
                + left
                + chart_w * index / max(1, len(self.data) - 1)
            )

            date_text = str(day)[-2:]

            label = make_label(
                date_text,
                9,
                KTheme.MUTED,
                halign="center"
            )

            label.size_hint = (None, None)
            label.size = (dp(30), dp(20))
            label.pos = (
                x - dp(15),
                self.y
            )

            self.add_widget(label)

class StatisticsPage(PageBase):
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        root,box=self.body("Statistik","Ringkasan dan grafik sederhana")
        box.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(42),
            on_release=lambda *_:self.app.navigate("dashboard")
        ))
        s=self.app.analytics.month_summary(); a=self.app.analytics.averages()
        grid=GridLayout(cols=2,spacing=dp(8),size_hint_y=None,height=dp(120))
        for t,v in [("Pemasukan",s["income"]),("Pengeluaran",s["expense"]),("Rata-rata",a.get("expense",0)),("Top kategori",self.app.analytics.top_expense()[0])]:
            c=KCard(size_hint_y=None,height=dp(55)); c.add_widget(make_label(t,10,KTheme.MUTED)); c.add_widget(make_label(money(v) if isinstance(v,(int,float)) else v,13,KTheme.TEXT,True)); grid.add_widget(c)
        box.add_widget(grid)
        charts=BoxLayout(
            orientation="horizontal",
            spacing=dp(10),
            size_hint_y=None,
            height=dp(360)
        )

        category_card=KCard(
            size_hint_x=1,
            size_hint_y=None,
            height=dp(280)
        )
        category_card.add_widget(
            make_label("Pengeluaran per kategori",15,KTheme.TEXT,True)
        )

        totals=self.app.analytics.category_totals()

        category_data=sorted(
            totals.items(),
            key=lambda x:x[1],
            reverse=True
        )

        category_card.add_widget(
            BarChart(
                category_data,
                size_hint_y=None,
                height=max(
                    dp(180),
                    dp(34) * len(category_data) + dp(20)
                )
            )
        )

        daily_card=KCard(
            size_hint_x=1,
            size_hint_y=None,
            height=dp(300)
        )
        daily_card.add_widget(
            make_label("Pengeluaran harian",15,KTheme.TEXT,True)
        )

        daily=self.app.analytics.daily_totals()

        daily_data=sorted(daily.items())[-30:]

        daily_card.add_widget(
            LineChart(
                daily_data,
                size_hint_y=None,
                height=dp(240)
            )
        )

        # Ringkasan pengeluaran harian dari data yang tampil di grafik
        if daily_data:
            highest_day, highest_value = max(
                daily_data, key=lambda item: item[1]
            )
            lowest_day, lowest_value = min(
                daily_data, key=lambda item: item[1]
            )
            average_value = sum(
                value for _, value in daily_data
            ) / len(daily_data)

            summary = BoxLayout(
                orientation="vertical",
                spacing=dp(2),
                size_hint_y=None,
                height=dp(76),
                padding=(dp(8), dp(4))
            )

            summary.add_widget(make_label(
                f"Tertinggi: {money(highest_value)} - {highest_day}",
                10, KTheme.TEXT, True
            ))
            summary.add_widget(make_label(
                f"Terendah: {money(lowest_value)} - {lowest_day}",
                10, KTheme.MUTED
            ))
            summary.add_widget(make_label(
                f"Rata-rata: {money(average_value)} per hari",
                10, KTheme.MUTED
            ))

            daily_card.add_widget(summary)

        charts.add_widget(category_card)
        charts.add_widget(daily_card)

        def resize_charts(widget,*_):
            if widget.width < dp(700):
                widget.orientation="vertical"
                widget.height=dp(700)
                category_card.height=dp(335)
                daily_card.height=dp(335)
            else:
                widget.orientation="horizontal"
                widget.height=dp(360)
                category_card.height=dp(340)
                daily_card.height=dp(340)

        charts.bind(width=resize_charts)
        Clock.schedule_once(
            lambda *_: resize_charts(charts),
            0
        )

        box.add_widget(charts)
        self.clear_widgets(); self.add_widget(root)

class HistoryPage(PageBase):
    def on_pre_enter(self, *_):
        self.refresh()

    def refresh(self, period="Semua", kind="Semua",
                query="", start="", end=""):
        root, box = self.body(
            "Riwayat",
            "Cari dan filter transaksi berdasarkan tanggal"
        )

        box.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(42),
            on_release=lambda *_: self.app.navigate("dashboard")
        ))

        controls = GridLayout(
            cols=2, spacing=dp(7),
            size_hint_y=None, height=dp(105)
        )

        p = Spinner(
            text=period,
            values=["Semua", "Hari Ini", "2 Minggu Ini",
                    "Bulan Ini", "Bulan Lalu"],
            background_color=KTheme.CARD2,
            color=KTheme.TEXT
        )
        k = Spinner(
            text=kind,
            values=["Semua", "Pemasukan", "Pengeluaran"],
            background_color=KTheme.CARD2,
            color=KTheme.TEXT
        )
        controls.add_widget(p)
        controls.add_widget(k)
        controls.add_widget(KButton(
            text="Terapkan",
            on_release=lambda *_: apply_filters()
        ))
        controls.add_widget(KButton(
            text="Export CSV", kind="ghost",
            on_release=lambda *_: self.app.export_csv()
        ))
        controls.add_widget(KButton(
            text="Reset Pengeluaran", kind="danger",
            on_release=self.app.reset_expenses
        ))
        box.add_widget(controls)

        search_input = KInput(
            text=query,
            hint_text="Cari catatan, kategori, akun...",
            size_hint_y=None, height=dp(46)
        )
        box.add_widget(search_input)

        dates = GridLayout(
            cols=2, spacing=dp(8),
            size_hint_y=None, height=dp(58)
        )
        start_input = KInput(
            text=start,
            hint_text="Mulai YYYY-MM-DD",
            size_hint_y=None, height=dp(46)
        )
        end_input = KInput(
            text=end,
            hint_text="Akhir YYYY-MM-DD",
            size_hint_y=None, height=dp(46)
        )
        dates.add_widget(start_input)
        dates.add_widget(end_input)
        box.add_widget(dates)

        def apply_filters(*_):
            search_value = search_input.text.strip()
            start_value = start_input.text.strip()
            end_value = end_input.text.strip()

            try:
                if start_value:
                    parse_date(start_value)
                if end_value:
                    parse_date(end_value)
                if start_value and end_value:
                    if parse_date(start_value) > parse_date(end_value):
                        raise ValueError("Tanggal mulai melebihi tanggal akhir")
            except Exception:
                search_input.focus = False
                start_input.focus = True
                return

            self.refresh(
                p.text, k.text, search_value,
                start_value, end_value
            )

        box.add_widget(KButton(
            text="Cari dan Terapkan",
            kind="primary",
            size_hint_y=None,
            height=dp(46),
            on_release=apply_filters
        ))

        try:
            rows = self.app.tx.filter(
                period=p.text,
                kind=k.text,
                start=start_input.text.strip() or None,
                end=end_input.text.strip() or None
            )
        except (ValueError, TypeError):
            box.add_widget(make_label(
                "Format tanggal salah. Gunakan YYYY-MM-DD.",
                12, KTheme.DANGER
            ))
            self.clear_widgets()
            self.add_widget(root)
            return

        query_value = search_input.text.strip().lower()
        if query_value:
            found = []
            for tx in rows:
                category = self.app.categories.name(
                    tx["category_id"], tx["type"]
                )
                account = self.app.accounts.name(
                    tx.get("account_id", "cash")
                )
                searchable = " ".join([
                    str(tx.get("note", "")), str(category),
                    str(account), str(tx.get("date", "")),
                    str(tx.get("amount", ""))
                ]).lower()
                if query_value in searchable:
                    found.append(tx)
            rows = found

        if not rows:
            empty = KCard(
                size_hint_y=None, height=dp(120),
                padding=dp(16), spacing=dp(7)
            )
            empty.add_widget(make_label(
                "Belum ada transaksi", 17, KTheme.TEXT, True
            ))
            empty.add_widget(make_label(
                "Coba kata pencarian atau tanggal lain.",
                10, KTheme.MUTED
            ))
            empty.add_widget(KButton(
                text="Tambah transaksi", kind="primary",
                size_hint_y=None, height=dp(46),
                on_release=lambda *_: self.app.open_tx("expense")
            ))
            box.add_widget(empty)

        for tx in rows[:300]:
            card = KCard(
                size_hint_y=None, height=dp(82),
                orientation="vertical"
            )
            sign = "+" if tx["type"] == "income" else "-"
            color = (
                KTheme.SUCCESS if tx["type"] == "income"
                else KTheme.DANGER
            )
            category = self.app.categories.name(
                tx["category_id"], tx["type"]
            )
            account = self.app.accounts.name(
                tx.get("account_id", "cash")
            )
            card.add_widget(make_label(
                f'{tx["date"]} | {category}   '
                f'{sign}{money(tx["amount"])}',
                12, color, True
            ))
            card.add_widget(make_label(
                f'{tx.get("note", "") or "-"} | {account}',
                10, KTheme.MUTED
            ))
            actions = BoxLayout(
                size_hint_y=None, height=dp(30)
            )
            if tx["type"] in ("income", "expense"):
                actions.add_widget(KButton(
                    text="Edit", kind="ghost",
                    on_release=lambda *_, item=tx:
                        self.app.open_tx(item["type"], item)
                ))
            actions.add_widget(KButton(
                text="Hapus", kind="danger",
                on_release=lambda *_, txid=tx["id"]:
                    self.app.delete_tx(txid)
            ))
            card.add_widget(actions)
            box.add_widget(card)

        self.clear_widgets()
        self.add_widget(root)

class SettingsPage(PageBase):
    def on_pre_enter(self, *_):
        self.refresh()

    def refresh(self):
        root, box = self.body(
            "Pengaturan",
            "Profil, Quick Add, akun, kategori, dan data"
        )

        box.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(42),
            on_release=lambda *_: self.app.navigate("dashboard")
        ))

        # ==========================================================
        # ALOKASI UANG BULANAN
        # ==========================================================
        allocation_card = KCard(
            size_hint_y=None,
            height=dp(105),
            padding=dp(14),
            spacing=dp(8)
        )
        allocation_card.add_widget(make_label("ALOKASI UANG BULANAN", 15, KTheme.TEXT, True))
        allocation_card.add_widget(KButton(
            text="Atur alokasi bulanan",
            on_release=lambda *_: self.app.popup_form("Alokasi Uang Bulanan", MonthlyAllocationForm(self.app), .88)
        ))
        box.add_widget(allocation_card)

        # ==========================================================
        # TEMA
        # ==========================================================
        theme_card = KCard(
            size_hint_y=None,
            height=dp(125),
            padding=dp(16),
            spacing=dp(8)
        )

        theme_card.add_widget(
            make_label(
                "TEMA APLIKASI",
                16,
                KTheme.TEXT,
                True
            )
        )

        theme_buttons = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        theme_buttons.add_widget(
            KButton(
                text="Light",
                kind="ghost",
                on_release=lambda *_: self.app.set_theme("light")
            )
        )

        theme_buttons.add_widget(
            KButton(
                text="Dark",
                kind="primary",
                on_release=lambda *_: self.app.set_theme("dark")
            )
        )

        theme_card.add_widget(theme_buttons)
        box.add_widget(theme_card)

        # ==========================================================
        # PROFIL
        # ==========================================================
        profile = KCard(
            size_hint_y=None,
            height=dp(190),
            padding=dp(16),
            spacing=dp(8)
        )

        profile.add_widget(
            make_label(
                "PROFIL",
                16,
                KTheme.TEXT,
                True
            )
        )

        name = Field(
            "Nama pengguna",
            self.app.store.settings.get("profile", {}).get("name", "")
        )

        profile.add_widget(name)

        profile.add_widget(
            KButton(
                text="Simpan nama",
                on_release=lambda *_: self.app.save_name(name.input.text)
            )
        )

        box.add_widget(profile)

        # ==========================================================
        # QUICK ADD
        # ==========================================================
        quick = KCard(
            size_hint_y=None,
            height=dp(315),
            padding=dp(16),
            spacing=dp(8)
        )

        quick.add_widget(
            make_label(
                "QUICK ADD MAKAN",
                16,
                KTheme.TEXT,
                True
            )
        )

        self.quick_fields = {}

        for meal in ["Pagi", "Siang", "Malam"]:
            field = Field(
                meal,
                self.app.store.settings["quick_meals"].get(meal, 0)
            )

            self.quick_fields[meal] = field
            quick.add_widget(field)

        quick.add_widget(
            KButton(
                text="Simpan Quick Add",
                kind="food",
                on_release=lambda *_:
                    self.app.save_quick_fields(self.quick_fields)
            )
        )

        box.add_widget(quick)

        # ==========================================================
        # AKUN & KATEGORI
        # ==========================================================
        account_card = KCard(
            size_hint_y=None,
            height=dp(240),
            padding=dp(16),
            spacing=dp(8)
        )

        account_card.add_widget(
            make_label(
                "AKUN & KATEGORI",
                16,
                KTheme.TEXT,
                True
            )
        )

        account_card.add_widget(
            KButton(
                text="Kelola akun",
                on_release=lambda *_: self.app.open_accounts()
            )
        )

        account_card.add_widget(
            KButton(
                text="Transfer antar akun",
                on_release=lambda *_: self.app.open_transfer()
            )
        )

        account_card.add_widget(
            KButton(
                text="Kelola kategori pengeluaran",
                on_release=lambda *_:
                    self.app.open_categories("expense")
            )
        )

        account_card.add_widget(
            KButton(
                text="Kelola kategori pemasukan",
                on_release=lambda *_:
                    self.app.open_categories("income")
            )
        )

        box.add_widget(account_card)

        # ==========================================================
        # DATA & BACKUP
        # ==========================================================
        data_card = KCard(
            size_hint_y=None,
            height=dp(390),
            padding=dp(16),
            spacing=dp(8)
        )

        data_card.add_widget(
            make_label(
                "DATA & BACKUP",
                16,
                KTheme.TEXT,
                True
            )
        )

        data_card.add_widget(
            KButton(
                text="Backup sekarang",
                on_release=lambda *_: self.app.backup_now()
            )
        )

        data_card.add_widget(
            KButton(
                text="Restore backup",
                kind="warning",
                on_release=lambda *_: self.app.restore_backup()
            )
        )

        data_card.add_widget(
            KButton(
                text="Export JSON",
                on_release=lambda *_: self.app.export_json()
            )
        )

        data_card.add_widget(
            KButton(
                text="Export CSV",
                on_release=lambda *_: self.app.export_csv()
            )
        )

        data_card.add_widget(
            KButton(
                text="Laporan bulanan",
                kind="ghost",
                on_release=lambda *_: self.app.show_report()
            )
        )

        data_card.add_widget(
            KButton(
                text="Diagnostics",
                kind="ghost",
                on_release=lambda *_: self.app.show_diagnostics()
            )
        )

        data_card.add_widget(
            KButton(
                text="Repair data",
                kind="warning",
                on_release=lambda *_: self.app.repair_data()
            )
        )

        box.add_widget(data_card)

        # ==========================================================
        # FOOTER
        # ==========================================================
        footer = KCard(
            size_hint_y=None,
            height=dp(70),
            padding=dp(10)
        )

        footer.add_widget(
            make_label(
                "Mesin Pencatat Uang 3.0",
                12,
                KTheme.TEXT,
                True,
                halign="center"
            )
        )

        footer.add_widget(
            make_label(
                "Pembuat: Ali Fathoni",
                10,
                KTheme.MUTED,
                False,
                halign="center"
            )
        )

        box.add_widget(footer)

        self.clear_widgets()
        self.add_widget(root)

class DataPage(PageBase):
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        root,box=self.body("Data & Backup","Akun, kategori, file data, backup, restore, dan snapshot")
        box.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(42),
            on_release=lambda *_:self.app.navigate("dashboard")
        ))
        box.add_widget(KButton(text="+ Tambah akun",on_release=lambda *_:self.app.open_account_form()))
        for a in self.app.accounts.all():
            c=KCard(size_hint_y=None,height=dp(72),orientation="horizontal")
            c.add_widget(make_label(f'{ui_icon(a.get("icon"),"W")} {a["name"]}',13,KTheme.TEXT,True))
            c.add_widget(make_label(money(self.app.accounts.balance(a["id"])),12,KTheme.SUCCESS,True))
            c.add_widget(KButton(text="Edit",kind="ghost",on_release=lambda *_, account=a: self.app.open_account_form(account=account)))
            box.add_widget(c)
        box.add_widget(make_label(
            "Pengeluaran per kategori",
            15,
            KTheme.TEXT,
            True
        ))

        totals=self.app.analytics.category_totals()

        category_data=sorted(
            totals.items(),
            key=lambda x:x[1],
            reverse=True
        )

        box.add_widget(BarChart(
            category_data,
            size_hint_y=None,
            height=max(
                dp(180),
                dp(34) * len(category_data) + dp(20)
            )
        ))

        self.clear_widgets()
        self.add_widget(root)

class ConfirmAccountDeleteForm(BoxLayout):
    def __init__(self, app, account, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10),
            **kwargs
        )

        self.app = app
        self.account = account

        self.add_widget(make_label(
            f'Nonaktifkan akun "{account["name"]}"?',
            14,
            KTheme.TEXT,
            True
        ))

        self.add_widget(make_label(
            "Transaksi lama akun ini tetap disimpan.",
            11,
            KTheme.MUTED
        ))

        buttons = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        buttons.add_widget(KButton(
            text="Batal",
            kind="ghost",
            on_release=lambda *_: self.app.close_popup()
        ))

        buttons.add_widget(KButton(
            text="Ya, Hapus",
            kind="danger",
            on_release=self.confirm
        ))

        self.add_widget(buttons)

    def confirm(self, *_):
        try:
            self.app.accounts.deactivate(self.account["id"])

            if hasattr(self.app, "popup") and self.app.popup:
                self.app.popup.dismiss()

            self.app.popup_stack = []
            self.app.popup = None

            self.app.refresh_all()

            self.app.popup_form(
                "Kelola akun",
                AccountsPopup(self.app),
                .88
            )

        except Exception as e:
            self.app.alert("Gagal menghapus akun", str(e))

class AccountsPopup(BoxLayout):

    def __init__(self,app,**kwargs):
        super().__init__(orientation="vertical",padding=dp(12),spacing=dp(7),**kwargs)
        self.app=app

        self.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(44),
            on_release=lambda *_: app.close_popup()
        ))

        self.add_widget(KButton(
            text="Tambah akun",
            size_hint_y=None,
            height=dp(48),
            on_release=lambda *_:app.open_account_form()
        ))

        for a in app.accounts.active():
            r=BoxLayout(
                size_hint_y=None,
                height=dp(48),
                spacing=dp(5)
            )

            r.add_widget(make_label(
                f'{a["name"]}  {money(app.accounts.balance(a["id"]))}',
                11
            ))

            r.add_widget(KButton(
                text="Edit",
                kind="ghost",
                size_hint_x=None,
                width=dp(70),
                on_release=lambda *_ , account=a: app.open_account_form(account=account)
            ))

            r.add_widget(KButton(
                text="Hapus",
                kind="danger",
                size_hint_x=None,
                width=dp(70),
                on_release=lambda *_ , account=a: app.popup_form(
                    "Hapus akun",
                    ConfirmAccountDeleteForm(app, account),
                    .45
                )
            ))

            self.add_widget(r)

class CategoriesPopup(KScroll):
    def __init__(self,app,kind,**kwargs):
        super().__init__(**kwargs)
        self.app=app
        self.kind=kind

        box=BoxLayout(
            orientation="vertical",
            spacing=dp(7),
            padding=dp(4),
            size_hint_y=None
        )
        box.bind(minimum_height=box.setter("height"))

        box.add_widget(KButton(
            text="Kembali",
            kind="ghost",
            size_hint_y=None,
            height=dp(44),
            on_release=lambda *_: app.close_popup()
        ))

        box.add_widget(KButton(
            text="Tambah kategori",
            on_release=lambda *_:app.open_category_form(kind)
        ))

        cats=app.categories.expense_categories(False) if kind=="expense" else app.categories.income_categories(False)

        for c in cats:
            r=KCard(
                size_hint_y=None,
                height=dp(68),
                orientation="horizontal"
            )
            r.add_widget(make_label(
                c["name"],
                12,
                KTheme.TEXT,
                True
            ))
            r.add_widget(KButton(
                text="Edit",
                kind="ghost",
                on_release=partial(app.open_category_form,kind,c)
            ))
            box.add_widget(r)

        self.add_widget(box)

class NavBar(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(78),
            spacing=dp(8),
            padding=[dp(8), dp(8)],
            **kwargs
        )

        self.app = app
        self.buttons = {}

        for icon, label, key in [
            ("HOME", "Beranda", "dashboard"),
            ("FOOD", "Makan", "food"),
            ("...", "Lainnya", "more"),
        ]:
            btn = KButton(
                text=f"{icon}\n{label}",
                kind="ghost",
                font_size=sp(10),
                size_hint_x=1,
                on_release=lambda btn, k=key: self._select(k)
            )

            self.buttons[key] = btn
            self.add_widget(btn)
        self._select("dashboard")

    def _select(self, key):
        for k, btn in self.buttons.items():
            if k == key:
                btn.bg_color.rgba = KTheme.PRIMARY
            else:
                btn.bg_color.rgba = KTheme.CARD2

        if hasattr(self.app, "root_widget"):
            self.app.navigate(key)

    def set_active(self, key):
        if key == "dashboard":
            active = "dashboard"
        elif key == "food":
            active = "food"
        elif key == "more":
            active = "more"
        else:
            active = None

        for k, btn in self.buttons.items():
            if k == active:
                btn.bg_color.rgba = KTheme.PRIMARY
            else:
                btn.bg_color.rgba = KTheme.CARD2

class MonthlyAllocationForm(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(orientation="vertical", padding=dp(14), spacing=dp(7), **kwargs)
        self.app = app
        cfg = dict(app.store.settings.get("monthly_allocation", {}) or {})
        self.account_options = app.accounts.active() or [{"id": "cash", "name": "Cash"}]
        names = [a.get("name", "Akun") for a in self.account_options]
        selected = next((a.get("name", "Cash") for a in self.account_options
                         if a.get("id") == cfg.get("account_id")), names[0])
        self.amount = Field("Uang diterima per periode (Rp)", str(cfg.get("amount", 0) or ""))
        self.savings = Field("Tabungan fleksibel (Rp)", str(cfg.get("savings", 0) or ""))
        self.start_date = Field("Tanggal penerimaan terakhir (YYYY-MM-DD)", cfg.get("start_date") or iso_today())
        self.account_spinner = Spinner(
            text=selected,
            values=names,
            size_hint_y=None,
            height=dp(46),
            background_normal="",
            background_color=KTheme.CARD2,
            color=KTheme.TEXT,
            sync_height=True
        )
        self.add_widget(self.amount)
        self.add_widget(self.savings)
        self.add_widget(self.start_date)
        self.add_widget(make_label("Akun penerimaan", 11, KTheme.MUTED, True))
        self.add_widget(self.account_spinner)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        row.add_widget(KButton(text="Batal", kind="ghost", on_release=lambda *_: app.close_popup()))
        row.add_widget(KButton(text="Simpan", on_release=self.save))
        self.add_widget(row)

    def save(self, *_):
        try:
            amount = Validator.nonnegative_money(self.amount.input.text or "0", "Uang bulanan")
            savings = Validator.nonnegative_money(self.savings.input.text or "0", "Tabungan")
            if savings > amount:
                raise ValueError("Tabungan tidak boleh melebihi uang bulanan.")
            start = Validator.date(self.start_date.input.text, "Tanggal penerimaan").isoformat()
            account = next((a for a in self.app.accounts.active()
                            if a.get("name") == self.account_spinner.text), None)
            if not account:
                raise ValueError("Pilih akun penerimaan yang valid.")
            self.app.store.settings["monthly_allocation"] = {
                "enabled": amount > 0, "amount": amount, "savings": savings,
                "start_date": start, "account_id": account["id"]
            }
            self.app.store.autosave(
                "MONTHLY_ALLOCATION_SAVE",
                f"amount={amount};savings={savings};start={start};account={account['id']}"
            )
            self.app.close_popup()
            self.app.refresh_all()
            self.app.alert("Alokasi tersimpan", "Pengaturan alokasi uang bulanan berhasil disimpan.")
        except Exception as exc:
            self.app.alert("Gagal menyimpan", str(exc))


class MorePopup(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(10),
            spacing=dp(6),
            size_hint_x=1,
            size_hint_y=None,
            height=dp(390),
            **kwargs
        )

        self.app = app

        for text, key in [
            ("Anggaran", "budget"),
            ("Statistik", "stats"),
            ("Riwayat", "history"),
            ("Pengaturan", "settings"),
            ("Data & Backup", "data"),
        ]:
            btn = KButton(
                text=text,
                kind="ghost",
                size_hint=(None, None),
                width=dp(300),
                height=dp(52),
                pos_hint={"center_x": 0.5},
                on_release=lambda btn, k=key: self._go(k)
            )
            self.add_widget(btn)

        self.add_widget(
            KButton(
                text="Kembali",
                kind="ghost",
                size_hint=(None, None),
                width=dp(300),
                height=dp(52),
                pos_hint={"center_x": 0.5},
                on_release=lambda *_: app.close_popup()
            )
        )

    def _go(self, key):
        self.app.close_popup()
        self.app.navigate(key)

class MobileRoot(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="vertical",            spacing=0,
            padding=[0, dp(18), 0, dp(18)],
            **kwargs
        )

        self.app = app

        self.sm = ScreenManager(
            transition=FadeTransition(duration=.18)
        )

        self.sm.add_widget(DashboardPage(app, name="dashboard"))
        self.sm.add_widget(TransactionPage(app, "income", name="income"))
        self.sm.add_widget(TransactionPage(app, "expense", name="expense"))
        self.sm.add_widget(FoodPage(app, name="food"))
        self.sm.add_widget(BudgetPage(app, name="budget"))
        self.sm.add_widget(StatisticsPage(app, name="stats"))
        self.sm.add_widget(HistoryPage(app, name="history"))
        self.sm.add_widget(SettingsPage(app, name="settings"))
        self.sm.add_widget(DataPage(app, name="data"))

        # Konten utama memenuhi seluruh lebar layar.
        self.add_widget(self.sm)

        # Navbar selalu berada di bawah dan mengikuti lebar layar.
        self.navbar = NavBar(app)
        self.add_widget(self.navbar)

        self.sm.bind(
            current=lambda sm, current: self.navbar.set_active(current)
        )

class MobileFinanceApp(App):
    title=APP_NAME
    def _check_day_change(self, *_):
        import datetime
        today = datetime.date.today()
        if getattr(self, "_last_refresh_date", None) != today:
            self._last_refresh_date = today
            self.refresh_all()

    def on_resume(self):
        self._check_day_change()
        return True

    def build(self):
# if not KIVY_OK:
#     raise RuntimeError("Kivy belum terpasang. Gunakan Buildozer/python-for-android untuk APK.")
        self._prepare_paths()
        self.store=FinanceStore(self.data_path)
        # Use the original full application's service layer.
        self.accounts=AccountService(self.store)
        self.categories=CategoryService(self.store)
        self.periods=PeriodService(self.store)
        self.tx=TransactionService(self.store)
        self.budget=BudgetEngine(self.store)
        self.analytics=AnalyticsService(self.store)
        self.backup=BackupService(self.store)
        self.exporter=ExportService(self.store)
        self.report=ReportService(self.store)
        Window.clearcolor=KTheme.BG
        # High-density desktop preview; Android uses the device's native resolution.
        try:
            if os.environ.get("ANDROID_ARGUMENT") is None and Window.width > 900:
                Window.size=(520,920)
        except Exception:
            pass
        self.root_widget=MobileRoot(self)
        import datetime
        from kivy.clock import Clock
        self._last_refresh_date = datetime.date.today()
        Clock.schedule_interval(self._check_day_change, 30)
        return self.root_widget

    def _prepare_paths(self):
        base=getattr(self,"user_data_dir",None) or os.path.join(os.getcwd(),"mobile_data")
        os.makedirs(base,exist_ok=True)
        self.data_path=os.path.join(base,MOBILE_DATA_FILE)
        global DATA_FILE,BACKUP_DIR,EXPORT_DIR
        DATA_FILE=self.data_path
        BACKUP_DIR=os.path.join(base,MOBILE_BACKUP_DIR)
        EXPORT_DIR=os.path.join(base,MOBILE_EXPORT_DIR)
        os.makedirs(BACKUP_DIR,exist_ok=True); os.makedirs(EXPORT_DIR,exist_ok=True)

    def set_theme(self, mode):
        if mode == "light":
            KTheme.BG = KTheme.LIGHT_BG
            KTheme.CARD = KTheme.LIGHT_CARD
            KTheme.CARD2 = KTheme.LIGHT_CARD2
            KTheme.TEXT = KTheme.LIGHT_TEXT
            KTheme.MUTED = KTheme.LIGHT_MUTED
            KTheme.BORDER = KTheme.LIGHT_BORDER
        else:
            KTheme.BG = (0.035,0.047,0.075,1)
            KTheme.CARD = (0.065,0.082,0.125,1)
            KTheme.CARD2 = (0.090,0.112,0.170,1)
            KTheme.TEXT = (0.94,0.96,1,1)
            KTheme.MUTED = (0.57,0.63,0.72,1)
            KTheme.BORDER = (0.14,0.17,0.24,1)

        Window.clearcolor = KTheme.BG

        for widget in self.root_widget.walk():
            if isinstance(widget, KButton):
                widget.bg_color.rgba = widget._bg()
                widget.color = KTheme.TEXT if widget.kind=="ghost" else KTheme.WHITE

        self.refresh_all()

    def navigate(self,key):
        if key=="more":
            self.open_more(); return
        self.close_popup()
        if key in {screen.name for screen in self.root_widget.sm.screens}:
            self.root_widget.sm.current=key
            self.refresh_all()

    def refresh_all(self):
        if not hasattr(self, "root_widget") or self.root_widget is None:
            return

        for s in self.root_widget.sm.screens:
            try:
                s.refresh()
            except Exception:
                import traceback
                print(f"[REFRESH ERROR] Halaman {s.name}:")
                traceback.print_exc()

    def alert(self,title,message):
        box=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(10))
        box.add_widget(make_label(message,12,KTheme.TEXT))
        box.add_widget(KButton(text="OK",on_release=lambda *_:self.close_popup()))
        self.popup=FormPopup(title,box)
        self.popup.open()

    def popup_form(self,title,widget,height=.88):
        if hasattr(self,"popup") and self.popup:
            self.popup.dismiss()

        self.popup_stack=[]

        wrapper=BoxLayout(
            orientation="vertical",
            padding=[dp(14), dp(12), dp(14), dp(12)],
            spacing=dp(8)
        )

        if isinstance(widget, (KScroll, TextPopup)):
            wrapper.add_widget(widget)
        else:
            scroll=KScroll()
            widget.size_hint_y=None
            widget.bind(minimum_height=widget.setter("height"))
            scroll.add_widget(widget)
            wrapper.add_widget(scroll)

        self.popup=Popup(
            title=title,
            content=wrapper,
            size_hint=(.95,.88),
            separator_color=KTheme.PRIMARY,
            separator_height=dp(2),
            title_size=sp(16),
            title_align="left",
            background_color=KTheme.CARD
        )
        wrapper.opacity=0
        self.popup.open()

        Animation(
            opacity=1,
            duration=.16,
            t="out_quad"
        ).start(wrapper)

    def close_popup(self,*_):
        if hasattr(self,"popup") and self.popup:
            self.popup.dismiss()

        self.popup=None
        self.popup_stack=[]

    def open_tx(self,kind,tx=None):
        self.popup_form("Edit transaksi" if tx else ("Tambah pemasukan" if kind=="income" else "Tambah pengeluaran"),
                        TransactionForm(self,kind,tx))

    def delete_tx(self,txid):
        try:
            self.tx.delete(txid)
            self.refresh_all()
        except Exception as e:
            elf.alert("Gagal menghapus",str(e))

    def confirm_delete_account(self, account_id, account_name, *args):
        try:
            self.accounts.deactivate(account_id)
            self.close_popup()
            self.refresh_all()
            self.alert(
                "Akun dinonaktifkan",
                f"Akun {account_name} berhasil dinonaktifkan."
            )
        except Exception as e:
            self.alert("Gagal",str(e))
        try:
            self.tx.delete(txid); self.refresh_all()
        except Exception as e: self.alert("Gagal menghapus",str(e))

    def reset_expenses(self,*_):
        self.popup_form(
            "Konfirmasi Reset",
            ConfirmResetForm(self),
            .45
        )

    def quick_meal(self,label):
        self.popup_form(f"Quick Add {label}",QuickMealForm(self,label),.65)

    def open_transfer(self):
        self.popup_form("Transfer antar akun",TransferForm(self),.75)

    def open_account_form(self,account=None):
        self.popup_form("Edit akun" if account else "Tambah akun",AccountForm(self,account),.62)

    def open_accounts(self):
        self.popup_form("Kelola akun",AccountsPopup(self),.80)

    def open_category_form(self, kind="expense", category=None, *args):
        self.popup_form("Edit kategori" if category else "Tambah kategori",CategoryForm(self,kind,category),.70)

    def open_categories(self,kind):
        self.popup_form("Kategori pengeluaran" if kind=="expense" else "Kategori pemasukan",
                        CategoriesPopup(self,kind),.82)

    def open_budget_editor(self):
        self.popup_form("Editor anggaran",BudgetEditorForm(self),.90)

    def save_name(self,name):
        self.store.settings.setdefault("profile",{})["name"]=name.strip()
        self.store.save(); self.refresh_all(); self.alert("Tersimpan","Nama pengguna sudah diperbarui.")

    def save_quick(self):
        # Fallback used by text validation.
        self.store.save(); self.refresh_all()

    def save_quick_fields(self,fields):
        for meal,field in fields.items():
            self.store.settings["quick_meals"][meal]=parse_money(field.input.text)
        self.store.save(); self.refresh_all(); self.alert("Tersimpan","Pengaturan Quick Add disimpan.")

    def backup_now(self):
        try:
            path=self.backup.create("MANUAL")
            self.alert("Backup berhasil",path)
        except Exception as e: self.alert("Backup gagal",str(e))

    def restore_backup(self):
        self.popup_form("Restore backup",RestoreForm(self),.65)

    def export_json(self):
        try:
            os.makedirs(EXPORT_DIR,exist_ok=True)
            path=os.path.join(EXPORT_DIR,"data_keuangan_export.json")
            with open(path,"w",encoding="utf-8") as fh: json.dump(self.store.empty_data(),fh,ensure_ascii=False,indent=2)
            self.alert("Export JSON berhasil",path)
        except Exception as e: self.alert("Export gagal",str(e))

    def export_csv(self):
        try:
            os.makedirs(EXPORT_DIR,exist_ok=True)
            path=os.path.join(EXPORT_DIR,"transaksi.csv")
            self.exporter.csv_transactions(path,self.tx.all())
            self.alert("Export CSV berhasil",path)
        except Exception as e: self.alert("Export gagal",str(e))

    def show_report(self):
        try: text=self.report.text_report()
        except Exception: text=self.report.monthly_report()
        self.popup_form("Laporan bulanan",TextPopup(text, app=self),.88)

    def show_diagnostics(self):
        try:
            result=Diagnostics.check_store(self.store)
            text="Tidak ditemukan masalah." if not result else "\n".join(result)
        except Exception:
            try: text="\n".join(Diagnostics.check(self.store)) or "Tidak ditemukan masalah."
            except Exception as e: text=str(e)
        self.popup_form("Diagnostics",TextPopup(text, app=self),.70)

    def repair_data(self):
        try:
            result=Diagnostics.repair(self.store)
            self.refresh_all()
            self.alert("Repair selesai","\n".join(result) if result else "Data berhasil diperiksa dan diperbaiki.")
        except Exception as e: self.alert("Repair gagal",str(e))

    def open_more(self):
        self.popup_form("Menu",MorePopup(self),.55)

    def reload_store(self):
        self.close_popup()
        self.store=FinanceStore(self.data_path)
        self.accounts=AccountService(self.store); self.categories=CategoryService(self.store)
        self.periods=PeriodService(self.store); self.tx=TransactionService(self.store)
        self.budget=BudgetEngine(self.store); self.analytics=AnalyticsService(self.store)
        self.backup=BackupService(self.store); self.exporter=ExportService(self.store)
        self.report=ReportService(self.store)
        self.refresh_all()

    def on_pause(self):
        try: self.store.save()
        except Exception: pass
        return True

    def on_stop(self):
        try:
            self.store.save()
            if self.store.settings.get("auto_backup",True):
                self.backup.create("AUTO")
        except Exception: pass

if __name__ == "__main__":
    MobileFinanceApp().run()





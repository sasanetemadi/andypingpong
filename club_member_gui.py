import os
import sqlite3
import json
import tempfile
import webbrowser
import shutil
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageTk

    HAS_PIL = True
except Exception:  # Pillow not installed
    HAS_PIL = False

DB_FILE = "members.db"


class MemberDatabase:
    def __init__(self, db_path=DB_FILE):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self._create_table()

    def _create_table(self):
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                membership_id TEXT,
                name TEXT NOT NULL,
                phone TEXT,
                postal TEXT,
                address TEXT,
                city TEXT,
                email TEXT,
                photo_path TEXT,
                notes TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS member_photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL,
                photo_path TEXT NOT NULL
            )
            """
        )
        # Backwards-compatible migration for existing databases
        for column_def in [
            ("membership_id", "TEXT"),
            ("notes", "TEXT"),
            ("postal", "TEXT"),
            ("city", "TEXT"),
        ]:
            col, ctype = column_def
            try:
                cur.execute(f"ALTER TABLE members ADD COLUMN {col} {ctype}")
            except sqlite3.OperationalError:
                # Column probably already exists
                pass
        self.conn.commit()

    def get_member_photos(self, member_id):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT photo_path FROM member_photos WHERE member_id = ? ORDER BY id",
            (member_id,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]

    def set_member_photos(self, member_id, photo_paths):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM member_photos WHERE member_id = ?", (member_id,))
        for path in photo_paths:
            if not path:
                continue
            cur.execute(
                "INSERT INTO member_photos (member_id, photo_path) VALUES (?, ?)",
                (member_id, path),
            )

    def add_member(self, member):
        photos = member.get("photos") or []
        primary_photo = member.get("photo_path", "")
        if photos:
            primary_photo = photos[0]
        elif primary_photo:
            photos = [primary_photo]
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO members (membership_id, name, phone, postal, address, city, email, photo_path, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                member.get("membership_id", ""),
                member.get("name", ""),
                member.get("phone", ""),
                member.get("postal", ""),
                member.get("address", ""),
                member.get("city", ""),
                member.get("email", ""),
                primary_photo,
                member.get("notes", ""),
            ),
        )
        member_id = cur.lastrowid
        if member_id is not None:
            self.set_member_photos(member_id, photos)
        self.conn.commit()

    def update_member(self, member_id, member):
        photos = member.get("photos") or []
        primary_photo = member.get("photo_path", "")
        if photos:
            primary_photo = photos[0]
        elif primary_photo:
            photos = [primary_photo]
        cur = self.conn.cursor()
        cur.execute(
            """
            UPDATE members
            SET membership_id = ?, name = ?, phone = ?, postal = ?, address = ?, city = ?, email = ?, photo_path = ?, notes = ?
            WHERE id = ?
            """,
            (
                member.get("membership_id", ""),
                member.get("name", ""),
                member.get("phone", ""),
                member.get("postal", ""),
                member.get("address", ""),
                member.get("city", ""),
                member.get("email", ""),
                primary_photo,
                member.get("notes", ""),
                member_id,
            ),
        )
        self.set_member_photos(member_id, photos)
        self.conn.commit()

    def delete_member(self, member_id):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM member_photos WHERE member_id = ?", (member_id,))
        cur.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self.conn.commit()

    def list_members(self, order_by="name"):
        valid_columns = {"membership_id", "name", "phone", "postal", "address", "city", "email"}
        if order_by not in valid_columns:
            order_by = "name"
        cur = self.conn.cursor()
        cur.execute(
            f"SELECT id, membership_id, name, phone, postal, address, city, email, photo_path, notes FROM members ORDER BY {order_by}"
        )
        rows = cur.fetchall()
        members = []
        for row in rows:
            members.append(
                {
                    "id": row[0],
                    "membership_id": row[1],
                    "name": row[2],
                    "phone": row[3],
                    "postal": row[4],
                    "address": row[5],
                    "city": row[6],
                    "email": row[7],
                    "photo_path": row[8],
                    "notes": row[9],
                }
            )
        return members

    def get_member(self, member_id):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, membership_id, name, phone, postal, address, city, email, photo_path, notes FROM members WHERE id = ?",
            (member_id,),
        )
        row = cur.fetchone()
        if not row:
            return None
        member = {
            "id": row[0],
            "membership_id": row[1],
            "name": row[2],
            "phone": row[3],
            "postal": row[4],
            "address": row[5],
            "city": row[6],
            "email": row[7],
            "photo_path": row[8],
            "notes": row[9],
        }
        photos = self.get_member_photos(row[0])
        if not photos and row[8]:
            photos = [row[8]]
        member["photos"] = photos
        return member

    def import_from_json(self, json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("JSON must be a list of member objects")
        for m in data:
            if not isinstance(m, dict):
                continue
            self.add_member(
                {
                    "membership_id": m.get("membership_id", ""),
                    "name": m.get("name", ""),
                    "phone": m.get("phone", ""),
                    "postal": m.get("postal", ""),
                    "address": m.get("address", ""),
                    "city": m.get("city", ""),
                    "email": m.get("email", ""),
                    "photo_path": m.get("photo", m.get("photo_path", "")),
                    "notes": m.get("notes", ""),
                }
            )


class MemberFormDialog(tk.Toplevel):
    def __init__(self, master, title="Member", member=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.member = member or {}
        self.result = None
        self.photos = []
        self.copy_photos_var = tk.BooleanVar(value=True)
        self.photo_folder_var = tk.StringVar(value="club_photos")

        self.transient(master)
        self.grab_set()

        self._build_widgets()
        self._fill_from_member()

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

    def _build_widgets(self):
        pad = {"padx": 5, "pady": 3}

        tk.Label(self, text="Membership ID:").grid(row=0, column=0, sticky="e", **pad)
        self.membership_id_var = tk.StringVar()
        tk.Entry(self, textvariable=self.membership_id_var, width=40).grid(row=0, column=1, **pad)

        tk.Label(self, text="Name:").grid(row=1, column=0, sticky="e", **pad)
        self.name_var = tk.StringVar()
        tk.Entry(self, textvariable=self.name_var, width=40).grid(row=1, column=1, **pad)

        tk.Label(self, text="Phone:").grid(row=2, column=0, sticky="e", **pad)
        self.phone_var = tk.StringVar()
        tk.Entry(self, textvariable=self.phone_var, width=40).grid(row=2, column=1, **pad)

        tk.Label(self, text="Postal:").grid(row=3, column=0, sticky="e", **pad)
        self.postal_var = tk.StringVar()
        tk.Entry(self, textvariable=self.postal_var, width=40).grid(row=3, column=1, **pad)

        tk.Label(self, text="Address:").grid(row=4, column=0, sticky="e", **pad)
        self.address_var = tk.StringVar()
        tk.Entry(self, textvariable=self.address_var, width=40).grid(row=4, column=1, **pad)

        tk.Label(self, text="City:").grid(row=5, column=0, sticky="e", **pad)
        self.city_var = tk.StringVar()
        tk.Entry(self, textvariable=self.city_var, width=40).grid(row=5, column=1, **pad)

        tk.Label(self, text="Email:").grid(row=6, column=0, sticky="e", **pad)
        self.email_var = tk.StringVar()
        tk.Entry(self, textvariable=self.email_var, width=40).grid(row=6, column=1, **pad)

        tk.Label(self, text="Photos:").grid(row=7, column=0, sticky="ne", **pad)
        self.photo_var = tk.StringVar()
        photo_frame = tk.Frame(self)
        photo_frame.grid(row=7, column=1, sticky="w", **pad)
        # List of photo paths
        self.photo_listbox = tk.Listbox(photo_frame, height=4, width=35, exportselection=False)
        self.photo_listbox.pack(side="left", fill="both", expand=True)
        photo_scroll = ttk.Scrollbar(photo_frame, orient="vertical", command=self.photo_listbox.yview)
        photo_scroll.pack(side="left", fill="y")
        self.photo_listbox.configure(yscrollcommand=photo_scroll.set)
        self.photo_listbox.bind("<<ListboxSelect>>", self._on_photo_select)

        btns_frame = tk.Frame(photo_frame)
        btns_frame.pack(side="left", padx=5)
        tk.Button(btns_frame, text="Choose Photos...", command=self._choose_photo).pack(fill="x", pady=(0, 2))
        tk.Button(btns_frame, text="Remove", command=self._remove_current_photo).pack(fill="x")

        # Photo preview inside dialog (no fixed size to avoid excessive whitespace)
        self.preview_image_label = tk.Label(self, relief="sunken")
        self.preview_image_label.grid(row=8, column=0, columnspan=2, padx=5, pady=(0, 5))
        self._preview_photo_image = None

        note = tk.Label(
            self,
            text="(Click 'Choose Photos...' to select files. A preview will be shown if possible.)",
            fg="gray",
            anchor="w",
        )
        note.grid(row=9, column=0, columnspan=2, sticky="w", padx=5, pady=(0, 5))

        copy_frame = tk.Frame(self)
        copy_frame.grid(row=10, column=0, columnspan=2, sticky="w", padx=5, pady=(0, 5))
        tk.Checkbutton(
            copy_frame,
            text="Copy selected photos into local folder on OK",
            variable=self.copy_photos_var,
        ).pack(side="left")
        tk.Label(copy_frame, text="Folder:").pack(side="left", padx=(10, 2))
        tk.Entry(copy_frame, textvariable=self.photo_folder_var, width=18).pack(side="left")

        tk.Label(self, text="Notes:").grid(row=11, column=0, sticky="ne", **pad)
        self.notes_text = tk.Text(self, width=40, height=3)
        self.notes_text.grid(row=11, column=1, **pad)

        btn_frame = tk.Frame(self)
        btn_frame.grid(row=12, column=0, columnspan=2, pady=10)
        tk.Button(btn_frame, text="OK", width=10, command=self._on_ok).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", width=10, command=self._on_cancel).pack(side="left", padx=5)

    def _resolve_photo_path(self, path):
        if not path:
            return path
        if os.path.isabs(path):
            return path
        return os.path.join(os.getcwd(), path)

    def _sanitize_folder_part(self, text):
        cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in (text or ""))
        cleaned = cleaned.strip("_-")
        return cleaned or "member"

    def _copy_photos_to_local_folder(self, src_paths):
        folder_name = (self.photo_folder_var.get() or "").strip() or "club_photos"
        member_part = self._sanitize_folder_part(self.name_var.get().strip())
        timestamp = int(time.time())
        dest_dir = os.path.join(os.getcwd(), folder_name, f"{member_part}_{timestamp}")
        os.makedirs(dest_dir, exist_ok=True)

        copied = []
        for p in src_paths:
            if not p:
                continue
            abs_src = self._resolve_photo_path(p)
            if not os.path.exists(abs_src):
                continue
            filename = os.path.basename(abs_src)
            base, ext = os.path.splitext(filename)
            dest_path = os.path.join(dest_dir, filename)
            counter = 1
            while os.path.exists(dest_path):
                dest_path = os.path.join(dest_dir, f"{base}_{counter}{ext}")
                counter += 1
            try:
                shutil.copy2(abs_src, dest_path)
            except Exception:
                continue
            copied.append(os.path.relpath(dest_path, os.getcwd()))
        return copied

    def _fill_from_member(self):
        self.membership_id_var.set(self.member.get("membership_id", ""))
        self.name_var.set(self.member.get("name", ""))
        self.phone_var.set(self.member.get("phone", ""))
        self.postal_var.set(self.member.get("postal", ""))
        self.address_var.set(self.member.get("address", ""))
        self.city_var.set(self.member.get("city", ""))
        self.email_var.set(self.member.get("email", ""))
        existing_photos = self.member.get("photos") or []
        primary_photo = self.member.get("photo_path", "")
        if not existing_photos and primary_photo:
            existing_photos = [primary_photo]
        self.photos = list(existing_photos)
        self._refresh_photo_list()
        notes = self.member.get("notes", "") or ""
        self.notes_text.delete("1.0", tk.END)
        self.notes_text.insert("1.0", notes)

    def _choose_photo(self):
        paths = filedialog.askopenfilenames(
            parent=self,
            title="Select Photo",
            filetypes=[
                ("Image files", "*.png;*.jpg;*.jpeg;*.gif;*.bmp"),
                ("All files", "*.*"),
            ],
        )
        if paths:
            for p in paths:
                if not p:
                    continue
                if p not in self.photos:
                    self.photos.append(p)
            self._refresh_photo_list()

    def _remove_current_photo(self):
        sel = self.photo_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.photos):
            del self.photos[idx]
        self._refresh_photo_list()

    def _on_photo_select(self, event=None):
        sel = self.photo_listbox.curselection()
        if not sel:
            if self.photos:
                self.photo_var.set(self.photos[0])
                self._update_photo_preview(self.photos[0])
            else:
                self.photo_var.set("")
                self._update_photo_preview("")
            return
        idx = sel[0]
        if 0 <= idx < len(self.photos):
            path = self.photos[idx]
            self.photo_var.set(path)
            self._update_photo_preview(path)

    def _refresh_photo_list(self):
        self.photo_listbox.delete(0, tk.END)
        for p in self.photos:
            self.photo_listbox.insert(tk.END, p)
        if self.photos:
            self.photo_listbox.selection_clear(0, tk.END)
            self.photo_listbox.selection_set(0)
            self.photo_listbox.activate(0)
            self.photo_var.set(self.photos[0])
            self._update_photo_preview(self.photos[0])
        else:
            self.photo_var.set("")
            self._update_photo_preview("")

    def _update_photo_preview(self, path):
        resolved = self._resolve_photo_path(path)
        if not resolved or not os.path.exists(resolved):
            self.preview_image_label.configure(image="", text="No preview available")
            self._preview_photo_image = None
            return
        try:
            if HAS_PIL:
                img = Image.open(resolved)
                img.thumbnail((200, 150))
                self._preview_photo_image = ImageTk.PhotoImage(img)
            else:
                # Fallback: Tkinter's PhotoImage (works reliably for PNG/GIF)
                self._preview_photo_image = tk.PhotoImage(file=resolved)
            self.preview_image_label.configure(image=self._preview_photo_image, text="")
        except Exception:
            self.preview_image_label.configure(image="", text="Cannot load image")
            self._preview_photo_image = None

    def _on_ok(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("Validation", "Name is required.", parent=self)
            return
        primary_photo = self.photo_var.get().strip()
        if self.photos:
            primary_photo = self.photos[0]
        elif primary_photo:
            self.photos = [primary_photo]

        if self.copy_photos_var.get() and self.photos:
            copied = self._copy_photos_to_local_folder(self.photos)
            self.photos = copied
            primary_photo = copied[0] if copied else ""
        self.result = {
            "membership_id": self.membership_id_var.get().strip(),
            "name": name,
            "phone": self.phone_var.get().strip(),
            "postal": self.postal_var.get().strip(),
            "address": self.address_var.get().strip(),
            "city": self.city_var.get().strip(),
            "email": self.email_var.get().strip(),
            "photo_path": primary_photo,
            "photos": self.photos,
            "notes": self.notes_text.get("1.0", tk.END).strip(),
        }
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()


class MemberApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Club Member Database")
        self.geometry("1050x550")
        self.minsize(950, 450)

        self.db = MemberDatabase()
        self.sort_by = tk.StringVar(value="name")

        self._current_photo_image = None
        self._thumbnail_images = []

        self._build_widgets()
        self._load_members()

    def _build_widgets(self):
        top_frame = tk.Frame(self)
        top_frame.pack(side="top", fill="x", padx=5, pady=5)

        tk.Button(top_frame, text="Add Member", command=self._add_member).pack(side="left", padx=2)
        tk.Button(top_frame, text="Edit Selected", command=self._edit_member).pack(side="left", padx=2)
        tk.Button(top_frame, text="Delete Selected", command=self._delete_member).pack(side="left", padx=2)
        tk.Button(top_frame, text="Import JSON...", command=self._import_json).pack(side="left", padx=10)

        tk.Label(top_frame, text="Sort by:").pack(side="left", padx=(20, 2))
        sort_box = ttk.Combobox(
            top_frame,
            textvariable=self.sort_by,
            values=["membership_id", "name", "phone", "address", "email"],
            state="readonly",
            width=12,
        )
        sort_box.pack(side="left")
        sort_box.bind("<<ComboboxSelected>>", lambda e: self._load_members())

        tk.Button(top_frame, text="Refresh", command=self._load_members).pack(side="left", padx=10)

        tk.Button(top_frame, text="Print Selected", command=self._print_selected).pack(side="right", padx=2)
        tk.Button(top_frame, text="Print All", command=self._print_all).pack(side="right", padx=2)

        main_frame = tk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=5, pady=5)

        tree_frame = tk.Frame(main_frame)
        tree_frame.pack(side="left", fill="both", expand=True)

        columns = ("id", "membership_id", "name", "phone", "postal", "address", "city", "email", "photo_path", "notes")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("id", text="ID")
        self.tree.heading("membership_id", text="Member ID")
        self.tree.heading("name", text="Name")
        self.tree.heading("phone", text="Phone")
        self.tree.heading("postal", text="Postal")
        self.tree.heading("address", text="Address")
        self.tree.heading("city", text="City")
        self.tree.heading("email", text="Email")
        self.tree.heading("photo_path", text="Photo")
        self.tree.heading("notes", text="Notes")

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("membership_id", width=90, anchor="w")
        self.tree.column("name", width=140, anchor="w")
        self.tree.column("phone", width=110, anchor="w")
        self.tree.column("postal", width=90, anchor="w")
        self.tree.column("address", width=200, anchor="w")
        self.tree.column("city", width=120, anchor="w")
        self.tree.column("email", width=180, anchor="w")
        self.tree.column("photo_path", width=150, anchor="w")
        self.tree.column("notes", width=200, anchor="w")

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        # Right panel for photo preview and notes of selected member
        detail_frame = tk.Frame(main_frame, relief="groove", bd=1)
        detail_frame.pack(side="right", fill="y", padx=(8, 0))

        tk.Label(detail_frame, text="Photo Preview").pack(anchor="w", padx=5, pady=(5, 0))
        self.detail_photo_label = tk.Label(detail_frame, relief="sunken", width=220, height=160)
        self.detail_photo_label.pack(padx=5, pady=5)

        # Thumbnail gallery (scrollable horizontally)
        thumb_container = tk.Frame(detail_frame)
        thumb_container.pack(fill="x", padx=5, pady=(0, 5))
        self.thumb_canvas = tk.Canvas(thumb_container, height=80)
        self.thumb_canvas.pack(side="left", fill="x", expand=True)
        thumb_scroll = ttk.Scrollbar(thumb_container, orient="horizontal", command=self.thumb_canvas.xview)
        thumb_scroll.pack(side="bottom", fill="x")
        self.thumb_canvas.configure(xscrollcommand=thumb_scroll.set)
        self.thumbnails_frame = tk.Frame(self.thumb_canvas)
        self.thumb_canvas.create_window((0, 0), window=self.thumbnails_frame, anchor="nw")
        self.thumbnails_frame.bind(
            "<Configure>",
            lambda e: self.thumb_canvas.configure(scrollregion=self.thumb_canvas.bbox("all")),
        )

        tk.Label(detail_frame, text="Notes").pack(anchor="w", padx=5, pady=(5, 0))
        self.detail_notes_text = tk.Text(detail_frame, width=28, height=10, state="disabled", wrap="word")
        self.detail_notes_text.pack(padx=5, pady=5, fill="both", expand=True)

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    def _load_members(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        members = self.db.list_members(order_by=self.sort_by.get())
        for m in members:
            self.tree.insert(
                "",
                "end",
                iid=str(m["id"]),
                values=(
                    m["id"],
                    m.get("membership_id", ""),
                    m["name"],
                    m["phone"],
                    m.get("postal", ""),
                    m["address"],
                    m.get("city", ""),
                    m["email"],
                    m["photo_path"],
                    m.get("notes", ""),
                ),
            )
        self._update_detail_panel()

    def _on_tree_select(self, event=None):
        self._update_detail_panel()

    def _update_detail_panel(self):
        ids = self._selected_ids()
        if not ids:
            self.detail_photo_label.configure(image="", text="No selection")
            self._current_photo_image = None
            # Clear thumbnails
            for w in getattr(self, "thumbnails_frame", []).winfo_children() if hasattr(self, "thumbnails_frame") else []:
                w.destroy()
            self._thumbnail_images = []
            self.detail_notes_text.configure(state="normal")
            self.detail_notes_text.delete("1.0", tk.END)
            self.detail_notes_text.insert("1.0", "")
            self.detail_notes_text.configure(state="disabled")
            return
        member = self.db.get_member(ids[0])
        if not member:
            return
        # Collect all photos for this member
        photos = member.get("photos") or []
        primary_path = member.get("photo_path", "")
        if not photos and primary_path:
            photos = [primary_path]

        # Clear existing thumbnails
        if hasattr(self, "thumbnails_frame"):
            for w in self.thumbnails_frame.winfo_children():
                w.destroy()
        self._thumbnail_images = []

        def show_main_photo(p):
            if not p:
                self.detail_photo_label.configure(image="", text="No image")
                self._current_photo_image = None
                return
            resolved = p if os.path.isabs(p) else os.path.join(os.getcwd(), p)
            if not os.path.exists(resolved):
                self.detail_photo_label.configure(image="", text="No image")
                self._current_photo_image = None
                return
            try:
                if HAS_PIL:
                    img = Image.open(resolved)
                    img.thumbnail((220, 160))
                    self._current_photo_image = ImageTk.PhotoImage(img)
                else:
                    self._current_photo_image = tk.PhotoImage(file=resolved)
                self.detail_photo_label.configure(image=self._current_photo_image, text="")
            except Exception:
                self.detail_photo_label.configure(image="", text="Cannot load image")
                self._current_photo_image = None

        # Build thumbnails
        for idx, p in enumerate(photos):
            if not p:
                continue
            resolved = p if os.path.isabs(p) else os.path.join(os.getcwd(), p)
            if not os.path.exists(resolved):
                continue
            try:
                if HAS_PIL:
                    img = Image.open(resolved)
                    img.thumbnail((80, 60))
                    thumb_img = ImageTk.PhotoImage(img)
                else:
                    thumb_img = tk.PhotoImage(file=resolved)
            except Exception:
                continue
            self._thumbnail_images.append(thumb_img)
            lbl = tk.Label(self.thumbnails_frame, image=thumb_img, relief="raised", borderwidth=1)
            lbl.grid(row=0, column=idx, padx=2, pady=2)
            lbl.bind("<Button-1>", lambda e, path=p: show_main_photo(path))

        # Show first available photo, or clear if none
        first_path = photos[0] if photos else primary_path
        show_main_photo(first_path)

        notes = member.get("notes", "") or ""
        self.detail_notes_text.configure(state="normal")
        self.detail_notes_text.delete("1.0", tk.END)
        self.detail_notes_text.insert("1.0", notes)
        self.detail_notes_text.configure(state="disabled")

    def _selected_ids(self):
        selection = self.tree.selection()
        ids = []
        for iid in selection:
            try:
                ids.append(int(iid))
            except ValueError:
                continue
        return ids

    def _add_member(self):
        dlg = MemberFormDialog(self, title="Add Member")
        self.wait_window(dlg)
        if dlg.result:
            self.db.add_member(dlg.result)
            self._load_members()

    def _edit_member(self):
        ids = self._selected_ids()
        if not ids:
            messagebox.showinfo("Edit Member", "Please select a member to edit.", parent=self)
            return
        member = self.db.get_member(ids[0])
        if not member:
            messagebox.showerror("Edit Member", "Could not load selected member.", parent=self)
            return
        dlg = MemberFormDialog(self, title="Edit Member", member=member)
        self.wait_window(dlg)
        if dlg.result:
            self.db.update_member(member["id"], dlg.result)
            self._load_members()

    def _delete_member(self):
        ids = self._selected_ids()
        if not ids:
            messagebox.showinfo("Delete Member", "Please select at least one member to delete.", parent=self)
            return
        if not messagebox.askyesno(
            "Delete Member",
            f"Delete {len(ids)} selected member(s)?",
            parent=self,
        ):
            return
        for mid in ids:
            self.db.delete_member(mid)
        self._load_members()

    def _import_json(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Select JSON File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.db.import_from_json(path)
        except Exception as e:
            messagebox.showerror("Import JSON", f"Failed to import JSON:\n{e}", parent=self)
            return
        messagebox.showinfo("Import JSON", "Import completed.", parent=self)
        self._load_members()

    def _print_selected(self):
        ids = self._selected_ids()
        if not ids:
            messagebox.showinfo("Print", "Please select at least one member to print.", parent=self)
            return
        members = []
        for mid in ids:
            m = self.db.get_member(mid)
            if m:
                members.append(m)
        if not members:
            messagebox.showerror("Print", "No valid members to print.", parent=self)
            return
        self._print_members(members)

    def _print_all(self):
        members = self.db.list_members(order_by=self.sort_by.get())
        if not members:
            messagebox.showinfo("Print", "No members to print.", parent=self)
            return
        self._print_members(members)

    def _print_members(self, members):
        html_parts = [
            "<html><head><meta charset='utf-8'><title>Member List</title>",
            "<style>body{font-family:Arial, sans-serif;} table{border-collapse:collapse;width:100%;} th,td{border:1px solid #ccc;padding:4px 6px;text-align:left;} th{background:#eee;}</style>",
            "</head><body>",
            "<h2>Club Members</h2>",
            "<table>",
            "<tr><th>ID</th><th>Member ID</th><th>Name</th><th>Phone</th><th>Postal</th><th>Address</th><th>City</th><th>Email</th><th>Photo Path</th><th>Notes</th></tr>",
        ]
        for m in members:
            notes_raw = m.get("notes", "") or ""
            notes_html = notes_raw.replace("\n", "<br>")
            html_parts.append(
                f"<tr><td>{m['id']}</td><td>{m.get('membership_id','')}</td><td>{m['name']}</td><td>{m['phone']}</td><td>{m.get('postal','')}</td><td>{m['address']}</td><td>{m.get('city','')}</td><td>{m['email']}</td><td>{m['photo_path']}</td><td>{notes_html}</td></tr>"
            )
        html_parts.extend(["</table>", "</body></html>"])
        html = "".join(html_parts)

        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".html", encoding="utf-8") as f:
            f.write(html)
            temp_path = f.name
        webbrowser.open(f"file://{os.path.abspath(temp_path)}")


if __name__ == "__main__":
    app = MemberApp()
    app.mainloop()

CLUB MEMBER DATABASE GUI
=========================

This folder contains a Python desktop application to manage a club member database.

Files you may see here:
- club_member_gui.py   (main program)
- members.db           (SQLite database; created automatically on first run if missing)
- README.txt           (this instructions file)


1. REQUIREMENTS
---------------

- Operating system: Windows (10/11 recommended).
- Python: Version 3.8 or newer.
  - Download from: https://www.python.org/downloads/
  - During installation, check: "Add Python to PATH".
- Tkinter: Included with the standard Python installer on Windows.
- Optional (recommended): Pillow for better image support.

To install Pillow (once):

    pip install Pillow


2. FILES NEEDED FROM THE AUTHOR
-------------------------------

You should receive from the author:

- club_member_gui.py
- Optionally: members.db (only if you want their existing data).

You can put these files in any folder, for example:

    C:\club_app\
        club_member_gui.py
        members.db   (optional)

If members.db is not present, the program will create a new empty database on first run.

Note: the database stores only file paths to photos. If you receive members.db but not the
actual image files in the same locations, photo previews may show "No image".


3. HOW TO RUN THE PROGRAM (PYTHON)
----------------------------------

1) Open Command Prompt or PowerShell.
2) Go to the folder where club_member_gui.py is located. For example:

    cd C:\club_app

3) Run:

    python club_member_gui.py

If that does not work, you may try:

    python3 club_member_gui.py

A window titled "Club Member Database" should appear.

If you see errors about images or Pillow, install Pillow:

    pip install Pillow

Then run the script again.


4. HOW TO BUILD A STANDALONE EXE (PYINSTALLER)
----------------------------------------------

If you want a single .exe file that can be run without installing Python on other
machines, you can use PyInstaller.

1) Install PyInstaller (once):

    pip install pyinstaller

2) In the folder with club_member_gui.py, run:

    cd C:\club_app
    pyinstaller --onefile club_member_gui.py

3) After it finishes, look for:

    C:\club_app\dist\club_member_gui.exe

4) To run the EXE:

    C:\club_app\dist\club_member_gui.exe

You can copy/share club_member_gui.exe. Windows SmartScreen or antivirus may warn
because it is a custom-built executable; you may need to explicitly allow it.


5. HOW THE PROGRAM WORKS
------------------------

5.1 Database and saving
-----------------------

- The program uses SQLite as a file-based database.
- Database file name: members.db (in the same folder as club_member_gui.py).
- If members.db does not exist, it will be created automatically.
- Every time you add, edit, delete, or import members, the change is saved.
- When you start the program again, it loads all members from members.db.

You do not need to work with SQLite directly; this is handled within the program.


5.2 Main window layout
----------------------

After starting the program, the main window shows:

- Top bar buttons:
  - Add Member        : Open dialog to add a new member.
  - Edit Selected     : Edit the currently selected member.
  - Delete Selected   : Delete one or more selected members.
  - Import JSON...    : Import members from a JSON file.
  - Sort by           : Dropdown to change the sort order.
  - Print Selected    : Print only selected members.
  - Print All         : Print all members.

- Left side: member list table with columns:
  - ID
  - Member ID
  - Name
  - Phone
  - Address
  - Email
  - Photo (file path)
  - Notes

- Right side: details of the selected member:
  - Photo Preview (if the file exists and can be loaded)
  - Notes (read-only text area)


5.3 Adding a member (manual input)
----------------------------------

1) Click "Add Member".
2) In the dialog:
   - Membership ID: Optional code (for example, "001" or "A-123").
   - Name        : Required.
   - Phone       : Optional.
   - Address     : Optional.
   - Email       : Optional.
   - Photo       : Click "Choose Photo..." and select an image file.
                   If possible, a preview will be shown.
   - Notes       : Optional text (can contain multiple lines).
3) Click OK to save or Cancel to discard.
4) The new member appears in the table and is stored in members.db.


5.4 Editing a member
--------------------

1) Click on a row in the member table to select a member.
2) Click "Edit Selected".
3) Modify the fields you want to change.
4) Click OK.
5) Changes are saved to members.db and the table updates.


5.5 Deleting members
--------------------

1) Select one or more rows in the table (Ctrl+Click or Shift+Click for multiple).
2) Click "Delete Selected".
3) Confirm the deletion.
4) The selected members are permanently removed from members.db.


5.6 Sorting the list
--------------------

Use the "Sort by" dropdown at the top of the window.
Options:
- membership_id
- name
- phone
- address
- email

When you change the selection, the list reloads in that order.


5.7 Importing members from JSON
-------------------------------

The program can import member data from a JSON file.

Expected JSON structure: a list of member objects. Example:

[
  {
    "membership_id": "001",
    "name": "Alice Smith",
    "phone": "555-1234",
    "address": "123 Main St",
    "email": "alice@example.com",
    "photo": "C:/path/to/photo1.jpg",
    "notes": "Paid dues for 2025.\nVIP member."
  },
  {
    "membership_id": "002",
    "name": "Bob Jones",
    "phone": "555-5678",
    "address": "456 Oak Ave",
    "email": "bob@example.com",
    "photo_path": "C:/path/to/photo2.jpg",
    "notes": "Prefers email contact."
  }
]

- The file must contain a JSON list.
- Each list item must be a JSON object (dictionary-like) with keys:
  - membership_id (optional)
  - name          (recommended; used as primary label)
  - phone         (optional)
  - address       (optional)
  - email         (optional)
  - photo or photo_path (path to an image file)
  - notes         (optional)

To import:
1) In the program, click "Import JSON...".
2) Select the JSON file.
3) On success, a message box shows "Import completed." and the list updates.

Note: Importing adds rows to the database; it does not clear existing data.


5.8 Printing members
--------------------

The program generates an HTML page and opens it in your default web browser.
You then use the browser's print feature.

Print Selected:
1) Select one or more rows in the table.
2) Click "Print Selected".
3) A browser window opens showing a table with:
   - ID, Member ID, Name, Phone, Address, Email, Photo Path, Notes.
4) Use the browser's print function (Ctrl+P) to print or save as PDF.

Print All:
1) Click "Print All" (no selection required).
2) The browser opens a table with all members in the database.
3) Use the browser's print function.


6. TROUBLESHOOTING
------------------

- If the script will not start and says Python is not recognized:
  Make sure Python is installed and added to PATH, or run with the full path
  to python.exe.

- If you see errors about Tkinter:
  Ensure you installed the standard Python from python.org, not a minimal
  distribution that omits Tkinter.

- If photos do not show:
  - Make sure the file paths stored in the database are valid on this machine.
  - Install Pillow for better image format support:

        pip install Pillow

- If antivirus or SmartScreen warns about the EXE built with PyInstaller:
  This is common for custom executables. You may need to click "More info"
  and then "Run anyway" if you trust the source.

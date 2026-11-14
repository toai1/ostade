Ostade - Desktop Application for Lawyers
=======================================

A private legal operating system for lawyers: publish legal insights, build a
verified profile, and run the practice itself - matters, clients, documents,
hearings, deadlines, invoices, e-signature and a client portal - locally on your
machine. The bundled FileManager and file-conversion toolkit (Arabic OCR,
scanning, PDF/video/audio conversion) remain available.

=============================================================================
DEMO ACCOUNTS - KEEP FOR YOUR REFERENCE
=============================================================================

Every seeded demo lawyer uses the same password:

    Password: mizan12345

    Email                     Username            Practice
    ------------------------- ------------------- ------------------------------
    amina@mizan.demo          amina.benali        Family law & mediation
    karim@mizan.demo          karim.haddad        Corporate, tax & compliance
    yasmine@mizan.demo        yasmine.zerrouki    Criminal defence & human rights
    nadia@mizan.demo          nadia.farsi         IP, technology & data contracts
    omar@mizan.demo           omar.tayeb          Immigration & labour law

Use amina@mizan.demo / mizan12345 for the quickest start.

There is no pre-seeded "owner" or "guest" account. Earlier builds shipped an
owner@mizan.app login; it is not part of the current demo data, and those
credentials will not work. Create your own account from the Register page, or
reset the demo data as shown below.

Guest / client access:
- Register with the "guest" account type to explore what a non-lawyer can see.
- For the client portal, open a matter as a lawyer and use "Share with client".
  Each portal link is scoped to that one matter; the client never sees internal
  notes or other files.

=============================================================================
PRACTICE FEATURES
=============================================================================

1. Matters      - the spine: client, documents, hearings, deadlines, notes,
                  invoices, signatures and portal access in one file.
2. Clients      - intake, contacts, conflict checks and portal invitations.
3. Calendar     - hearings, deadlines and reminders, filtered per matter.
4. Invoices     - sequential numbering, line items, VAT, print view, manual
                  CIB / Edahabia / PayPal records, optional online checkout.
5. Signatures   - draw-to-sign requests with a SHA-256 content hash and a full
                  audit trail (a simple electronic signature, not qualified).
6. Search       - search across matters, clients, documents and the network.
7. Reviews      - verified client reviews tied to a real matter, with replies.
8. Verification - bar-number and card submission reviewed by an administrator.
9. Ostade       - the legal assistant, using the bundled offline model or your
                  own provider key, with the offline law base as fallback.
10. Network     - legal feed, profiles, directory, messages and file manager.

=============================================================================
QUICK START AFTER INSTALLATION
=============================================================================

1. Launch Ostade from the Start menu or desktop shortcut.
2. The backend starts automatically on port 9876 (loopback only).
3. Log in with amina@mizan.demo / mizan12345.
4. Open "Practice" in the navigation bar, then "Matters" and create a matter.
5. Add a hearing or deadline, then share the matter with a client to test the
   portal and e-signature flow.

Resetting the demo data (Windows):

    Close Ostade, then rename or delete:

        %APPDATA%\Ostade\data\convertx.db

    The seeded database is restored from the copy shipped with the app on the
    next launch. Your own data is lost, so back it up first.

=============================================================================
TROUBLESHOOTING
=============================================================================

If the app fails to start:
- Close any other running Ostade window (the shell is single-instance).
- Check that port 9876 is not already in use.
- View logs in the app console for detailed error messages.

If a login fails:
- Use the exact email from the table above; usernames are not accepted here.
- Passwords are case-sensitive. The demo password is mizan12345.
- Legacy owner@mizan.app / guest.demo@mizan.app credentials are no longer seeded.

For support, visit: https://ostade.app/support

=============================================================================
LICENSE
=============================================================================

Ostade 1.1.0
Copyright (c) 2026 Ostade

This software is licensed under the MIT license.
See the included licenses.json for full terms.

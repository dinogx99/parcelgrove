# <img src="assets/readme/icon.svg" width="36" alt="Parcelgrove icon"> Parcelgrove

Match a CSV attachment list to files on disk, organize copies by group and verify their contents before handoff.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/readme/hero.svg">
  <img src="assets/readme/hero.gif" width="100%" alt="Five attachment references resolve to two copies, a duplicate, a missing file and an ambiguous name.">
</picture>

An event organizer can pack each outing separately while keeping the source library intact. A repeated attachment can share one copy within a group. A name that matches two paths stays unresolved.

## Try it offline

Python 3.11 or newer is the only runtime requirement. Run these commands from the project folder.

~~~sh
python parcelgrove.py demo demo
python parcelgrove.py verify demo/collection
~~~

Open **demo/collection/index.html**. The fictional events list contains five references. Two files were copied, one was already present in its group, one was missing and one had two possible matches. Inspect **manifest.json** for destination paths, byte counts and SHA-256 digests.

![Attachment inventory showing verified copies, a duplicate and two unresolved names](preview.png)

## Read the handoff

| File | What to check |
| --- | --- |
| `index.html` | Resolve missing and ambiguous filenames before sharing |
| `manifest.json` | Follow each reference to its copy and checksum |
| `collection.zip` | Inspect the optional archive and the metadata it contains |

## Use a spreadsheet or Airtable CSV export

Save a UTF-8 CSV and gather the corresponding files in a separate library folder. Use your own column names. This example groups by Event and selects only rows marked Open.

~~~sh
python parcelgrove.py collect demo/events.csv demo/library plan --field Files --group Event --where Stage=Open --preview
python parcelgrove.py collect demo/events.csv demo/library output --field Files --group Event --where Stage=Open --archive
python parcelgrove.py verify output
~~~

Repeat **--field** for additional attachment columns. Quote names or filters containing spaces. The filter is an exact comparison. Each destination must be new and outside the library.

| Input in an attachment cell | What happens |
| --- | --- |
| agenda.txt | Looks for one matching filename anywhere under the library |
| agenda.txt;route.txt | Checks both names, also supported on separate lines |
| `agenda.txt (https://example.invalid/a), route.txt (https://example.invalid/b)` | Uses the displayed filenames |
| `https://example.invalid/files/route.txt` | Uses the decoded final URL segment |

This is an offline CSV workflow. The program never opens a URL or requests credentials. For URL-only exports with opaque identifiers, supply local filenames in a separate column. Semicolons and newlines separate entries, so rename files containing those characters before importing.

## Review before sharing

Matching ignores filename case. Resolve ambiguous names manually. Identical content within a group points to one copy. The same content in different groups gets separate copies. The optional ZIP contains the report, manifest and copied files. Review them for private content and metadata before sharing.

Verification checks the recorded copies against the manifest. It cannot establish the origin of a file or detect an altered manifest. A failed run can leave partial output. Use a fresh destination when retrying.

<details>
<summary>Check the examples locally</summary>

Install pytest and run **python -m pytest -q** to test grouping, filters, archive contents, tampering and path boundaries.

</details>

[Static banner](assets/readme/hero.svg)

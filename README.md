# Tesla dashcam recovery

The script and guide from my StefInDev video about recovering deleted Tesla dashcam footage.

When you recover encrypted Tesla recordings with file carving, you lose the original names and dates and end up with hundreds of files like `f33152.mp4`. `tesla_find_incident.py` reads the timestamp stored inside each file, so you can find the minutes you need without decrypting and watching everything.

The script:

- checks that each `.mp4` has an encrypted Tesla header and skips anything else
- reads the timestamp and converts it to your time zone
- sorts the recordings and saves them to a CSV
- filters them by a time range

It only reads the first 8,192 bytes of each file. It doesn't change, decrypt or upload anything.

## Before you start

- Stop using the USB drive right away. In the car, go to **Controls > Safety** and turn Dashcam off before taking the drive out. New recordings can overwrite the deleted ones.
- If Windows offers to scan and fix the drive, choose **Continue without scanning**.
- Always recover files to a different drive, never back to the USB.

You need:

- [DMDE](https://dmde.com/). The free edition is enough: it recovers up to 4,000 files from a selected folder at a time.
- [Python](https://www.python.org/downloads/) 3.9 or newer. There is nothing else to install.
- The Tesla account linked to the car, to decrypt the footage.

## Step 1. Try the normal recovery first

1. Open the USB drive in DMDE and go to `$Root > TeslaCam > EncryptedClips > RecentClips`.
2. If you see deleted recordings, select them and click **Recover**. Leave **deleted** checked and choose a folder on your computer.
3. Check the dates in the file names. If the moment you need is there, skip to [step 5](#step-5-decrypt-the-recordings).

If it isn't there, keep these files anyway. You need a few of them, still encrypted, as samples for the next step.

## Step 2. Scan for encrypted Tesla files

1. Put the encrypted samples in their own folder.
2. In DMDE, click **Full Volume Scan** and check **Include Raw search**.
3. Click **Raw: File Signatures...**, then **Add...**, then **(+) Use Samples**.
4. Enter `mp4` as the extension, choose your samples folder and run the detection. In my case DMDE found a shared signature at offset 16.
5. Give the new type a name, for example `Tesla Encrypted Dashcam`, and click **OK**.
6. Make sure the new type is checked in the list, then start the scan.

## Step 3. Recover the results

1. Open `$Raw > Other > Tesla Encrypted Dashcam`.
2. To hide files DMDE already found through the file system, open **Filter Raw Results** and choose **Minimal Raw results (exclude FS results)**.
3. Recover the files to a folder on your computer. Very small files are usually incomplete. My full one-minute recordings were around 40 MB each, so I started with the larger ones.

## Step 4. Find the right time

Download [`tesla_find_incident.py`](tesla_find_incident.py), or click **Code > Download ZIP** and unpack it. Open a terminal in that folder and run:

```
python tesla_find_incident.py
```

Paste the path to the folder with the recovered files, then enter the time range:

```
Paste the path to your recovered encrypted videos: D:\Recovered

Time range to look for, as YYYY-MM-DD HH:MM. Press Enter to skip.
From: 2026-01-31 18:00
To:   2026-01-31 18:20
```

The script prints the matching files and saves two reports next to itself:

| File | What's in it |
| --- | --- |
| `all_recordings.csv` | every recognized recording, sorted by time |
| `incident_candidates.csv` | only the recordings in your time range |

Each run replaces the previous reports. If you skip the time range, you only get `all_recordings.csv`.

You can also pass everything in one command:

```
python tesla_find_incident.py "D:\Recovered" --start "2026-01-31 18:00" --end "2026-01-31 18:20"
```

| Option | What it does |
| --- | --- |
| `--start`, `--end` | the time range; you can use just one of them |
| `--utc-offset=-5` | use this UTC offset instead of your computer's time zone |
| `--out FOLDER` | save the reports somewhere else |

**Leave a few minutes on each side.** In the recording I could compare with its original file name, the stored time was about a minute later than the time in the name, so it seems to mark the end of the clip.

Several files with almost the same time are normal: the car records from several cameras at once.

## Step 5. Decrypt the recordings

Go to [dashcam.tesla.com](https://dashcam.tesla.com/), sign in and drag in the files you picked. If one doesn't open, try the other files from the same minute. Recovered files can be damaged even when the header is fine.

## If something goes wrong

- **`python` is not recognized.** On Windows, try `py tesla_find_incident.py`. If that doesn't work either, install Python and check **Add python.exe to PATH** in the installer.
- **Valid headers: 0.** Check that you chose the encrypted files. Recordings that are already decrypted, or were never encrypted, are skipped.
- **The times are off by a few hours.** Set your time zone with `--utc-offset`.
- **Could not save the report.** Close the CSV if it's open in Excel and run the script again.

## How it works

An encrypted recording starts with two 4,096-byte headers, followed by the encrypted video. The script uses three fields from them:

| Offset | Size | Field |
| --- | --- | --- |
| `0x14` | 4 bytes | page size, always 4,096 |
| `0x1045` | 17 bytes | VIN |
| `0x1056` | 8 bytes | timestamp: Unix time, big-endian |

The first two are only used to check that the file really is a Tesla recording. The timestamp isn't encrypted, so it can be read without the key.

**Your VIN is inside every encrypted file**, so don't post them publicly. The script never prints it or saves it to the reports.

## Limits

I tested this on recordings from my own car. Tesla can change the format in an update, and then the offsets would need updating. Recovery isn't guaranteed either: once the data has been overwritten, it's gone.

Use this only for footage from your own car, or with the owner's permission. This project isn't affiliated with Tesla or DMDE.

## Credits

The file format was documented by [XGxF3/tesla-dashcam-decrypt](https://github.com/XGxF3/tesla-dashcam-decrypt/blob/main/WRITEUP.md).

## License

[MIT](LICENSE)

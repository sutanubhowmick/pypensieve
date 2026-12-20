# Problems and limits

## What it cannot do

- **Search for people by name.** There is no face recognition.
- **Read videos, RAW files or Apple Photos libraries.** Export photos from Apple Photos to a folder
  first.
- **Understand every caption.** It is good at things and scenes, and weak at counting, at reading
  text in photos, and at "without" or "not". Captions in other languages often fail.
- **Be fair in every case.** The models learned from large collections of images from the web and
  carry their mistakes and prejudices, which shows most in tags of people. Don't use them to make
  decisions about people.
- **Edit, delete or sort your photos.** It only reads them, and copies the ones you select.

What was tested: 1,000 photos from start to finish, and searching in a library of 25,000, both on
one Mac. On Windows and Linux, only the automatic tests were run so far. A much larger library may
be slower.

## When it goes wrong

**The command `pipx` is not found.** Install it first: see [Install](install.md). If you just did, open
a new terminal.

**The command `pensieve` is not found.** Run `pipx ensurepath`, then open a new terminal.

**`pensieve --version` prints 0.0.1, or the installation fails.** Your Python is probably 3.15, which
does not work yet. [Install it again with another Python](install.md#install-it-again-with-another-python).

**The computer becomes slow while photos are prepared.** The models need up to about 3 GB of
memory. Close other large programs, or press **Pause** and continue when you don't need the
computer.

**It stopped when the computer went to sleep.** It goes on when the computer wakes up. For a long
run, connect the charger and turn off automatic sleep.

**The download stops.** Press **Continue**. It goes on where it stopped.

**A photo could not be read.** The Library screen lists these photos with the reason. Usually the
file is damaged, or it is not really an image. The other photos are not affected.

**Folders were skipped on a Mac.** macOS protects some folders. Allow your terminal program under
*System Settings, Privacy & Security, Files and Folders*, then look for new photos again.

**New photos don't appear.** Open **Library** and press **Look for new and changed photos**.

**A photo has the wrong date.** It probably has no date inside, so the date of the file is used.
The large view says so: "date of the file".

**"Your Pensieve folder is missing".** It may be on a drive that is not connected. Connect it and
start again.

**Something else.** Please
[open an issue](https://github.com/sutanubhowmick/pypensieve/issues) with your operating system
and the message you saw. The file `indexing.log` in the Pensieve folder can help. It may contain
names of your photos, so read it before sharing.

## Start again from zero

Close Pensieve, delete the Pensieve folder and start `pensieve`. Your photos are not affected, but
the models are downloaded and the photos are prepared again.

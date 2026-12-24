---
title: White paper
description: How Pensieve finds a photo from a few words, in simple terms. Tags, arrows, one fair total, and a model made small enough for a laptop.
citation:
  title: "Pensieve: finding a photo by describing it, on your own computer"
  author: "Bhowmick, Sutanu"
  date: 2026/12/24
  pdf: pensieve-white-paper.pdf
  doi: "10.5281/zenodo.25603270"
  draft: false  # true hides the page from search engines and leaves out the citation tags
---

# Pensieve: finding a photo by describing it, on your own computer

<div class="authors">
<strong>Sutanu Bhowmick</strong><br>
Independent researcher<br>
<a href="https://orcid.org/0000-0001-9350-4803">ORCID 0000-0001-9350-4803</a> ·
<a href="mailto:sutanu@sutanubhowmick.com">sutanu@sutanubhowmick.com</a> ·
<a href="https://scholar.google.com/citations?user=-pgkA6MAAAAJ">Google Scholar</a><br>
White paper, version 1.0, December 2026. Describes pypensieve 0.1.0<br>
DOI <a href="https://doi.org/10.5281/zenodo.25603270">10.5281/zenodo.25603270</a>
</div>

<!-- web only -->
[Download the PDF](pensieve-white-paper.pdf)
<!-- end -->

## Summary

You remember the photo. You don't remember where it is. It is somewhere among thousands of files with names like
`IMG_4032.jpg`, and a computer can't search a photo the way it searches a letter. A photo has no words in it.

**Pensieve** is a free, open-source program that finds it. You type a few words, such as *a bicycle in the snow*, or
you give it a similar photo. Everything happens on your own computer. No photo is uploaded.

This paper explains how that works, with simple maths and pictures. It follows one search from the first word to the
result. Then it shows how a large model was made small enough for a laptop, and what the program still gets wrong.

| At a glance | |
|---|---|
| What goes in | A folder of photos, and a few words or an example photo |
| What comes out | Your photos, best match first. You can also browse by date and by tag |
| What it is made of | Two published models, RAM++ and CLIP, and some school maths |
| The right photo in the top 10 | 64% of 500 captions, among 1,998 photos |
| The same with one model alone | 54% with tags, 60% with CLIP |
| A search in 25,000 photos | 0.03 seconds for a short caption |
| Preparing the photos | A little over a second per photo, once |
| Download | 1.3 GB, once. After that it works without internet |
| Runs on | A laptop without a graphics card, with Python 3.11 to 3.14 |
| Licence | Apache 2.0, free to use and change |

The times are from my own laptop, an Apple M1 with 8 GB of memory.

## 1. What Pensieve is for

Many people have ten years of photos on a disk. The dates are there, so you can scroll. But often you don't
remember the date. You remember what was in the picture.

Online services can search photos by content. For that, you give them your photos. Pensieve is for people who would
rather keep them.

<figure>
<img src="idea.svg" alt="A folder of photos and a caption, a bicycle in the snow, go into Pensieve. Out come photos by date and tag, the photo that fits the caption, and photos that look like an example.">
<figcaption><strong>Figure 1.</strong> What goes in and what comes out. The search results shown are real. All photos in this paper come from a small demo library of 60 free photos.</figcaption>
</figure>

**What it is not for.** Pensieve doesn't know who is in a photo. It doesn't edit, move or delete anything. It only
reads your photos, helps you find them, and copies the ones you pick to a folder.

## 2. A photo is a grid of numbers

### 2.1 What the computer sees

A digital photo is a grid of small squares, the **pixels**. Each pixel has three numbers: how red, how green and how
blue it is. Each number lies between 0 and 255.

<figure>
<img src="pixels.svg" alt="A photo of a sleeping cat, 64 of its pixels enlarged, and the red value of each of those pixels as a number.">
<figcaption><strong>Figure 2.</strong> A small piece of the cat's fur, as a picture and as numbers.</figcaption>
</figure>

One of the models in this paper looks at photos of 384 by 384 pixels. That is 384 × 384 × 3 = 442,368 numbers.
Nowhere among them is the word *cat*.

### 2.2 Why the obvious way fails

Here is a simple plan. To find photos like this one, compare the numbers. Take two photos, subtract one from the
other, pixel by pixel, and look for the smallest difference.

It finds photos with similar colours in similar places. That is rarely what you want.

<figure>
<img src="neighbours.svg" alt="Top row: the photos closest in colour to a sleeping cat are two aerial views, a skyscraper and a tree. Bottom row: the photos closest in content are four other sleeping cats.">
<figcaption><strong>Figure 3.</strong> The same example, two ways to compare. For the top row, every photo was made 32 by 32 pixels small. The bottom row is Pensieve's own result.</figcaption>
</figure>

A grey sofa has much in common with a grey sky. The cat on it hardly matters. If the cat moves to the other side of the
sofa, nearly all the numbers change, and it is still a cat on a sofa.

So we need other numbers. They should say what is in the photo, and not where each colour is.

## 3. Two models that look at photos

A **model** here is a very long calculation with millions of fixed numbers in it. Those numbers were found by
showing the model millions of photos with texts, and correcting it a little each time. This is called **training**.
I trained nothing for Pensieve. It uses two published models, and each does something the other can't.

### 3.1 RAM++: a score for every tag

RAM++ is a model for tagging, by Xinyu Huang and co-authors [1]. It knows 4,585 tags, such as *bicycle*, *snow* and
*birthday cake*. For one photo it gives a score to every tag. A score near 1 means that the thing is there.

Roughly, it works in three steps:

1. It turns the photo into a map of 12 by 12 regions. Each region gets a list of numbers that describes what is there.
2. Every tag searches this map for the regions that matter to it. The result is one number, *z*. It is large if the
   photo fits the tag, and negative if it doesn't.
3. A simple formula turns *z* into a score between 0 and 1:

<p class="eq"><math display="block"><mi mathvariant="normal">score</mi><mo>=</mo><mfrac><mn>1</mn><mrow><mn>1</mn><mo>+</mo><msup><mi>e</mi><mrow><mo>−</mo><mi>z</mi></mrow></msup></mrow></mfrac></math></p>

This is the **sigmoid** function. For *z* = 0 the score is 0.5, for *z* = 3 it is 0.95, and for *z* = −3 it is 0.05.

When is a score high enough to show the tag? RAM++ comes with a limit for each tag. For most tags the limit is 0.65 or
0.80. For *bicycle* it is 0.90.

<figure>
<img src="tags.svg" alt="A photo of a person with a bicycle in deep snow. Its highest tag scores are bicycle, snow, man and person. A histogram shows that most of the 4,585 scores lie around 0.2.">
<figcaption><strong>Figure 4.</strong> One photo and its scores. Eleven tags pass their limit, nine of them among these 14. One is <i>blanket</i>. Perhaps the model means the snow.</figcaption>
</figure>

Look at the chart on the right. A tag that has nothing to do with the photo doesn't get 0. It gets about 0.2. So a
score isn't a probability, and this will matter in section 5.

Pensieve shows the tags that pass their limit. A typical photo has 11 of them. But it saves all 4,585 scores, because
the search needs them.

### 3.2 CLIP: captions and photos as arrows

CLIP is a model by Alec Radford and co-authors at OpenAI [2]. It has two halves. One half reads a photo. The other half
reads a sentence. Both give the same kind of answer: a list of 512 numbers.

Think of such a list as an **arrow**. With two numbers you can draw it on paper: so far to the right, so far up. With
512 numbers you can't draw it, but the maths stays the same.

CLIP was trained on 400 million pictures from the internet, each with its text. The training turned the arrow of each
picture towards the arrow of its own text, and away from the other texts. So a photo of a cat and the words *a sleeping
cat* now point in similar directions.

To compare two arrows, multiply their numbers in pairs and add everything up. All arrows here have length 1. Then
the sum is the cosine of the angle between them:

<p class="eq"><math display="block"><mi mathvariant="normal">closeness</mi><mo>=</mo><msub><mi>a</mi><mn>1</mn></msub><msub><mi>b</mi><mn>1</mn></msub><mo>+</mo><msub><mi>a</mi><mn>2</mn></msub><msub><mi>b</mi><mn>2</mn></msub><mo>+</mo><mo>…</mo><mo>+</mo><msub><mi>a</mi><mn>512</mn></msub><msub><mi>b</mi><mn>512</mn></msub><mo>=</mo><mi>cos</mi><mo>(</mo><mi mathvariant="normal">angle</mi><mo>)</mo></math></p>

Try it with two numbers. The arrows (0.6, 0.8) and (0.8, 0.6) give 0.48 + 0.48 = 0.96. They point almost the same way.
The arrows (0.6, 0.8) and (0.8, −0.6) give 0.48 − 0.48 = 0. They stand at a right angle.

<figure>
<img src="clip.svg" alt="Left: the caption a sleeping cat and the photo of the cat stand at 71 degrees, the photo of the bicycle at 81 degrees. Right: a table of closeness for six captions and six photos. The highest value in each row is the matching photo.">
<figcaption><strong>Figure 5.</strong> On the left, the angles between one caption and two photos. On the right, six captions and six photos. In every row, the right photo wins.</figcaption>
</figure>

The numbers may surprise you. Even the right photo is 71 degrees away from its caption, and its closeness is only
0.32. That is normal for CLIP. The value itself says little. What counts is which photo has the highest one.

### 3.3 Why two models?

Tags have names. You can read them, count them and browse them. But there are only 4,585.

CLIP reads the whole caption, also the words that aren't tags. But an arrow has no names. You can't browse 512 numbers.

They also make different mistakes. Section 4.5 shows how much that helps.

## 4. Searching with words

I'll explain it with one real search: *a bicycle in the snow*. In the demo library, three photos show a bicycle and
several show snow. Only one shows both.

### 4.1 Find the tags in the caption

Pensieve first leaves out small words like *a*, *in* and *the*. Then it looks for tags, and longer ones come first. So
*palm tree* is one tag, and not a palm and a tree. Our caption contains two: *bicycle* and *snow*.

If a word isn't a tag, Pensieve takes the tag closest in meaning. It finds it with CLIP's arrows. *Puppy* becomes
*dog*, and even *velocipede* becomes *bicycle*.

### 4.2 Ask for all of them

The photo should show a bicycle **and** snow. Each photo has a score for both. How do you make one number from two?

You could take the average. But suppose one photo scores 1.0 for *bicycle* and 0.1 for *snow*. Another scores 0.55 for
both. Their averages are the same, 0.55, and yet the first photo clearly has no snow.

So Pensieve multiplies the scores and takes the root:

<p class="eq"><math display="block"><mi mathvariant="normal">together</mi><mo>=</mo><msqrt><mrow><mi mathvariant="normal">bicycle</mi><mo>×</mo><mi mathvariant="normal">snow</mi></mrow></msqrt></math></p>

Now the first photo gets √(1.0 × 0.1) = 0.32, and the second still gets 0.55. One low score pulls the result down. This
is the **geometric mean**. With three tags you take the third root, and so on.

### 4.3 Put both models on the same scale

Now every photo has two numbers: *together* from the tags, and *closeness* from CLIP. We want to add them. But look
at the left side of figure 6. The tag values spread from 0.25 to 1. The closeness values all sit between 0.08 and
0.31. If you simply added them, the tags would decide nearly everything.

It is like adding marks from two exams, one out of 100 and one out of 10. The fair way is to ask how far each mark
is above the average, compared with how much the marks usually differ:

<p class="eq"><math display="block"><mi mathvariant="normal">standard</mi><mo>=</mo><mfrac><mrow><mi mathvariant="normal">value</mi><mo>−</mo><mi mathvariant="normal">average</mi></mrow><mi mathvariant="normal">spread</mi></mfrac></math></p>

The **spread** is the standard deviation over all photos. The result is often called a **z-score**.

For our caption, the average closeness is 0.141 and the spread is 0.040. The best photo has 0.312. So its standard
value is (0.312 − 0.141) / 0.040 = 4.3. It is 4.3 spreads above the average.

<figure>
<img src="scales.svg" alt="Left: tag values and closeness values of 60 photos lie in very different ranges. Right: in standard units they form one cloud, and the photo of the bicycle in the snow lies far away from it, at the top right.">
<figcaption><strong>Figure 6.</strong> Each dot is one of the 60 photos. On the right, both scales are the same. Photos on the same grey line have the same total. The bicycle in the snow is far ahead of all others.</figcaption>
</figure>

### 4.4 Add them up

The rest is easy. Each model counts for half:

<p class="eq"><math display="block"><mi mathvariant="normal">total</mi><mo>=</mo><mfrac><mrow><mi mathvariant="normal">standard</mi><mo>(</mo><mi mathvariant="normal">together</mi><mo>)</mo><mo>+</mo><mi mathvariant="normal">standard</mi><mo>(</mo><mi mathvariant="normal">closeness</mi><mo>)</mo></mrow><mn>2</mn></mfrac></math></p>

Then Pensieve sorts the photos by their total. Figure 7 shows the whole calculation.

<figure>
<img src="steps.svg" alt="A table with five photos. The bicycle in the snow has a total of 4.7. A snowy boulder and a bicycle without snow follow with 2.2, a snowy mountain with 1.8. The sleeping cat has minus 0.3.">
<figcaption><strong>Figure 7.</strong> One search, with every number. The boulder has snow but no bicycle. The third photo has a bicycle but no snow. Both come after the photo that has both. The cat is in place 31 of 60.</figcaption>
</figure>

That is all. There is no secret step. In code, it is about as long as in words:

```python
import numpy as np


def standard(values):
    return (values - values.mean()) / values.std()


# tag_scores: one row per photo, one column per tag found in the caption
# photos: one CLIP arrow per photo.  caption: the arrow of the caption
together = np.exp(np.log(tag_scores).mean(axis=1))  # the geometric mean
closeness = photos @ caption
total = (standard(together) + standard(closeness)) / 2
best_first = np.argsort(-total)
```

### 4.5 Does it help to use both?

One nice example proves nothing. So I tested it on a public collection, the Unsplash Lite Dataset [3], with 1,998 of
its photos. Each photo comes with a description, written by an AI. I used the description as a caption and asked: is
the photo it belongs to among the first ten results?

This is a strict test. Many photos may fit a caption, but only one counts as right. With blind guessing, you would be
right in 0.5% of the cases.

<figure>
<img src="captions-test.svg" alt="Left: tags alone find 54 percent, CLIP alone 60 percent, both together 64 percent. Right: the share against the weight of CLIP is a flat hill with its top at half and half.">
<figcaption><strong>Figure 8.</strong> How often the right photo is among the first ten. On the left, 500 captions. On the right, 500 other captions, used only to choose how much each model counts.</figcaption>
</figure>

| 500 captions | Tags only | CLIP only | Both |
|---|---|---|---|
| Right photo first | 23% | 25% | 29% |
| Right photo in the top 10 | 54% | 60% | 64% |
| Typical place of the right photo | 9 | 6 | 5 |

Is the gain real, or luck? I drew 500 captions at random from these 500, with repeats, and counted again. I did that
10,000 times. In 95% of the draws, both models together beat CLIP alone by 1.6 to 7.2 points. So the gain is probably
real, but it isn't large. Against the tags alone, it is 6.8 to 14.0 points.

The reason is that the models miss different photos:

| Which model has the photo in its top 10? | Share of the captions |
|---|---|
| Both | 45% |
| Only CLIP | 15% |
| Only the tags | 9% |
| Neither | 31% |

The right side of figure 8 shows that the exact mix hardly matters. Anything from 30% to 70% finds between 64% and 68%. I
chose the mix on one half of the captions and tested it on the other half. Otherwise I would have tested the answer on
the questions it came from.

## 5. Searching with a photo

Sometimes a photo says it better than words. You give Pensieve an example, and it finds photos with the same things in
them.

### 5.1 Everything looks alike, at first

The example gets its own 4,585 tag scores. Two photos are alike if their scores are alike. So treat each list of
scores as an arrow, and take the angle again.

It doesn't work. I took about 4,000 random pairs of photos. For nine pairs in ten, the similarity was between 0.93 and
0.98, whatever they showed. By this measure, a cat is nearly the same as a skyscraper.

The reason is in figure 4. Nearly all tags have nothing to do with the photo, and they all get about 0.2. Those
thousands of small scores are nearly the same in every photo, and they drown the few that matter.

The cure is simple. For each tag, work out its average over your whole library. Call that list *u*, for usual. Subtract
it from both photos before you compare them:

<p class="eq"><math display="block"><mi mathvariant="normal">similarity</mi><mo>=</mo><mfrac><mrow><mo>(</mo><mi>x</mi><mo>−</mo><mi>u</mi><mo>)</mo><mo>·</mo><mo>(</mo><mi>y</mi><mo>−</mo><mi>u</mi><mo>)</mo></mrow><mrow><mo>|</mo><mi>x</mi><mo>−</mo><mi>u</mi><mo>|</mo><mspace width="0.2em"></mspace><mo>|</mo><mi>y</mi><mo>−</mo><mi>u</mi><mo>|</mo></mrow></mfrac></math></p>

Here *x* and *y* are the scores of the two photos. The dot means multiply in pairs and add up, as before. The bars mean
the length of an arrow.

<figure>
<img src="centring.svg" alt="Left: with raw scores the similarity of random pairs is a narrow peak near 1. Right: after subtracting the usual scores it is a wide hill around 0.">
<figcaption><strong>Figure 9.</strong> The similarity of about 4,000 random pairs, from 25,000 photos. After the usual scores are taken away, the values spread around 0. Now a high value means something.</figcaption>
</figure>

What is left says how a photo differs from your other photos. That is what you notice, too. If all your photos are
from the beach, *sand* says nothing special about any of them.

### 5.2 What it finds

Figure 10 shows three searches. The third row is worth a look. No other photo shows a bicycle in the snow. So Pensieve
first gives the two other bicycles, then the snow. The similarities are lower there, and that is a fair warning.

<figure>
<img src="examples.svg" alt="Three example photos, each with its four closest photos. A sunset finds two sunsets by the sea, a beach and a city at night. A skyline at night finds three cities at night and a harbour. A bicycle in the snow finds two bicycles, a snowy boulder and a red car.">
<figcaption><strong>Figure 10.</strong> Three examples and what Pensieve finds, with the similarity below each photo. The demo library has only 60 photos, so the last ones in a row are often the best of the rest.</figcaption>
</figure>

### 5.3 Which model should do it?

CLIP can compare two photos as well. I tried it on 30 example photos from the same 1,998. For every photo in the first
five results, I marked by hand whether it shows the same main thing in the same kind of place. While marking, I
couldn't see which method had found it.

| Method | Good photos among the first five |
|---|---|
| Tag scores, usual scores taken away | 43% |
| Another list of numbers from inside RAM++ | 41% |
| Tag scores and CLIP, half and half | 36% |
| CLIP | 35% |

So Pensieve uses the tag scores alone. But this is a small test, and I did the marking myself. Take it as a hint, and
not as proof.

## 6. Making the model smaller

RAM++ is large. It holds 332 million numbers. Usually each one takes 32 bits, or 4 bytes. That makes a file of 1.3 GB,
and 1.7 seconds of work for each photo on my laptop. Can we use smaller numbers?

### 6.1 Rounding to 8 bits

With 8 bits you can write only 256 different numbers. So you need a ruler with about 256 marks, and you move each
number to the nearest mark. This is called **quantization**.

The largest number in the list sets the distance between the marks. With 127 marks on each side of zero:

<p class="eq"><math display="block"><mi mathvariant="normal">step</mi><mo>=</mo><mfrac><mi mathvariant="normal">largest</mi><mn>127</mn></mfrac><mspace width="2.5em"></mspace><mi mathvariant="normal">mark</mi><mo>=</mo><mi mathvariant="normal">round</mi><mrow><mo>(</mo><mfrac><mi mathvariant="normal">value</mi><mi mathvariant="normal">step</mi></mfrac><mo>)</mo></mrow></math></p>

You save only the mark, a whole number from −127 to 127. To get the value back, multiply it by the step. The error is at
most half a step.

### 6.2 One large number spoils it

The first version failed. The model became more than twice as fast. But when I searched with example photos, one
result in ten was different.

Here is why. Inside the model, long lists of numbers flow from one layer to the next. In a typical list, the largest
number is 13 times as large as a normal one. That one number sets the step for the whole list, and the marks end up far
apart. All the normal numbers get rounded too roughly.

The better way is to use many short rulers. Cut the list into blocks of 32 numbers, and give each block its own step.
Now a large number spoils only its own block.

Figure 11 shows this for seven small numbers from one list. The whole list goes from −1.498 to 1.775. The simple version
puts its 256 marks between these two ends, so they are 3.273 / 255 = 0.0128 apart. That is too rough here. The numbers
0.010 and 0.013 move to the same mark, and the model can no longer tell them apart. The numbers 0.001 and 0.002 both
become 0.

In their own block of 32, the largest number is only 0.355. So the marks of this block are 0.355 / 127 = 0.0028 apart, and
all seven numbers stay different.

<figure>
<img src="rounding.svg" alt="Left: seven small numbers on two rulers. On the coarse ruler, two numbers move to 0 and two others share the next mark. On the fine ruler each number gets its own mark. Right: the typical error inside RAM++ falls from 2.5 to 0.7 percent between the layers, and from 0.9 to 0.6 percent for the weights.">
<figcaption><strong>Figure 11.</strong> Rounding on a coarse and on a fine ruler. On the left, each blue dot is a real number from inside RAM++, and its orange line leads to the nearest mark. The more a line leans, the larger the error. On the right, the typical error in the whole model, compared with the size of the numbers. Grey is the simple version, and orange is the one Pensieve uses.</figcaption>
</figure>

The right side of the figure measures the error in the whole model. An error of 2.5% means that a number of size 1 changes
by about 0.025. RAM++ has two kinds of numbers:

- **The numbers between the layers** are new for every photo. Here the simple version used one ruler for a whole list. With
  blocks, the error falls from 2.5% to 0.7%.
- **The weights** are the fixed numbers from the training. The simple version already gave each column of them its own
  ruler, so there was less to gain. The error falls from 0.9% to 0.6%.

It costs a little. Each block also needs its step, which takes 32 bits more. That is 1 extra bit per number, so 9 bits
in place of 32.

You can check the file size with that. The method applies to 209 million of the numbers. The rest, mostly descriptions
of the tags, stays as it was. The saving is 209 million × (32 − 9) bits, or 600 MB. The real files went from 1,334 MB to
734 MB.

### 6.3 Is it still the same model?

I compared both 8-bit versions with the original on 1,006 photos. I had set the limit before the test: at least 98% of
the top 10 must stay the same.

| | Original, 32 bits | 8 bits, simple | 8 bits, in blocks |
|---|---|---|---|
| Size of RAM++ | 1,334 MB | 707 MB | 734 MB |
| Time per photo | 1.71 s | 0.74 s | 1.08 s |
| Same tags | | 89% | 98% |
| Same top 10, example photo | | 90.7% | **98.8%** |
| Same top 10, long captions | | 94.0% | **99.0%** |
| Same top 10, ten short captions | | 98.0% | **98.0%** |

The version with blocks passes, and Pensieve uses it. It is slower than the simple one, but it can be trusted. CLIP
stays in 32 bits, because it is small and fast enough.

## 7. Keeping up with a large library

### 7.1 Look once, search often

The models are slow. A search must be fast. So Pensieve does the slow part once. It looks at each photo one time, saves
the numbers, and never needs the photo again to search.

This takes a little over a second per photo. That is about 20 minutes for 1,000 photos, and about 8 hours for 25,000. It
runs in the background, newest photos first, and you can already search the ones that are ready. Every photo is saved as
soon as it is finished. If you stop, you lose at most the photo in progress. If the power fails, Pensieve may have to
prepare the last few again.

### 7.2 What is saved

| For each photo | Numbers | Bytes |
|---|---|---|
| Tag scores from RAM++ | 4,585 | 9,170 |
| Arrow from CLIP | 512 | 1,024 |

Each number takes 2 bytes. Such a number is exact to about three digits, and that is enough here. So a photo needs about
10 KB, much less than the photo itself. For 100,000 photos it is 1 GB. The small preview pictures take about 22 KB each.

The numbers, dates and tags go into one **SQLite** database. SQLite is a small database that lives in a single file. It needs no
server, and it saves either all of a photo's results or none of them.

### 7.3 The same table, turned

Think of the scores as a large table, with one row per photo and one column per tag. While Pensieve prepares photos,
it writes one row at a time. That is easy, because each new row goes at the end.

A search needs the opposite. For *a bicycle in the snow*, it needs two columns and all rows. But a disk stores a table
row by row. The two numbers it wants from each photo are 9 KB away from the next two.

<figure>
<img src="layout.svg" alt="The same small table stored in two ways. Photo by photo, the needed scores are scattered along the disk. Tag by tag, they form two solid runs.">
<figcaption><strong>Figure 12.</strong> The scores for <i>bicycle</i> and <i>snow</i>, in orange. Stored tag by tag, they lie next to each other.</figcaption>
</figure>

So Pensieve keeps a second copy, turned on its side: one row per tag. Now the search reads two short pieces and skips
the rest. For 100,000 photos, that is 0.4 MB in place of 917 MB.

The copy is made from the database. If it is lost, Pensieve makes it again. It is written in pieces of about 4,000
photos, so a new photo changes only one piece.

### 7.4 A small trick with squares

A search with an example photo does need all the scores. It also needs the length |*x* − *u*| for every photo. But the
usual scores *u* change whenever you add photos. Must all lengths be worked out again?

No. You know this from school: (*a* − *b*)<sup>2</sup> = *a*<sup>2</sup> − 2*ab* + *b*<sup>2</sup>. It holds for lists
of numbers, too:

<p class="eq"><math display="block"><msup><mrow><mo>|</mo><mi>x</mi><mo>−</mo><mi>u</mi><mo>|</mo></mrow><mn>2</mn></msup><mo>=</mo><msup><mrow><mo>|</mo><mi>x</mi><mo>|</mo></mrow><mn>2</mn></msup><mo>−</mo><mn>2</mn><mspace width="0.15em"></mspace><mi>x</mi><mo>·</mo><mi>u</mi><mo>+</mo><msup><mrow><mo>|</mo><mi>u</mi><mo>|</mo></mrow><mn>2</mn></msup></math></p>

The first part never changes, so it is saved once per photo. The last part is one number for the whole library. Only
the middle part needs work, and Pensieve does it while it reads the scores anyway. The saved scores stay as they are.

### 7.5 How fast it is

I timed both kinds of search in libraries of up to 100,000 photos. I filled them with random numbers, because the time
depends only on how many numbers there are. For a caption, CLIP must read it first. That takes about 25 milliseconds,
however many photos you have. Then the caption is compared with every photo, and that grows with the library.

<figure>
<img src="speed.svg" alt="Two charts of search time against library size, up to 100,000 photos. A caption search takes 25 milliseconds to read the caption plus up to 44 milliseconds to compare. A search with a photo rises to 82 milliseconds.">
<figcaption><strong>Figure 13.</strong> The time of one search, on a laptop. 100 milliseconds are a tenth of a second.</figcaption>
</figure>

| Photos | Short caption | Example photo, already tagged |
|---|---|---|
| 1,000 | 29 ms | 2 ms |
| 25,000 | 34 ms | 21 ms |
| 100,000 | 67 ms | 82 ms |

These are typical times, over 20 searches each, for the search itself. A few things add to them:

- A new example photo must be tagged first. That takes about a second.
- Each caption word that isn't a tag makes CLIP read once more. With the long captions of section 4.5, a search in
  25,000 photos took about 90 ms.
- Your browser has to show the photos.
- The first search after the start takes a few seconds longer, because the models are loaded.

People often use a special index for this kind of search, one that gives almost the right answer and skips most photos.
Pensieve doesn't. At this size, it can simply compare every photo and be exact.

## 8. The parts of the program

You use Pensieve in your browser, but there is no website behind it. The page comes from a small program on your own
computer, and it refuses connections from any other computer.

The slow work is done by a second program, the **worker**. The app is made with Streamlit, which runs its whole script
again after every click. A job that takes hours can't live there. So the worker runs on its own, and it goes on even if
you close the browser tab.

<figure>
<img src="parts.svg" alt="On your computer: a browser tab talks to the app. The app starts and pauses the worker. The worker reads the photo folder. Both use the Pensieve folder with the search copy, database, thumbnails and models. The models come from the internet, once.">
<figcaption><strong>Figure 14.</strong> Two programs share one folder. The app shows the pages and does the searching. The worker does the slow part.</figcaption>
</figure>

**What leaves your computer?** Nothing. Pensieve uses the internet once, to download the models. It checks that each
file arrived correctly. After that you can switch the internet off.

## 9. What it gets wrong

**It doesn't understand *not*.** This is the most surprising mistake. For the caption *a photo without a dog*, Pensieve
finds the tag *dog* and looks for dogs. CLIP reads *without*, but it hardly changes its arrow. So describe what is in
the photo, and leave out what isn't.

<figure>
<img src="limits.svg" alt="The caption a photo without a dog gives five photos of dogs. The caption a city, but not at night gives five photos of cities at night.">
<figcaption><strong>Figure 15.</strong> The first five results for two captions. All ten are wrong.</figcaption>
</figure>

**Some words have no good tag.** An unknown word gets the closest tag, and often that is the very vague tag *thing*.
This happens with *happy*, *two* and *blizzard*. Such a word then adds noise. CLIP still reads it, so the search doesn't
fail, but it gets worse.

**It counts badly.** For *two dogs*, the first result is a truck with many dogs.

**Tags can be silly.** The same truck is a pick-up. One of its tags is *plectrum*, the small piece of plastic for
playing a guitar.

**It misses photos.** In the test of section 4.5, the right photo was not in the top 10 for about one caption in three.
If a search fails, try other words. The filters for year and tag help too.

## 10. What to know before you use it

- **The tests use other people's photos.** The Unsplash photos are mostly good photos by photographers. Yours may be
  dark, blurred or screenshots. The captions were written by an AI, and people often write shorter ones.
- **The demo library is small and tidy.** I chose its 60 photos so that the pictures in this paper are easy to
  read. With thousands of photos, more of them will be nearly right.
- **Captions should be in English.** Both models learned mostly from English texts.
- **It needs memory.** Preparing photos uses up to 3 GB. Close other large programs meanwhile.
- **I measured the speed on one computer.** On Windows and Linux, the automatic tests with the real
  models pass, but nobody has timed them. The largest library I prepared with the app for these tests had 1,000 photos, so
  the 8 hours for 25,000 are an estimate.
- **The models learned from the internet.** They carry its mistakes and its prejudices. Pensieve only uses them to sort
  your own photos. Don't use them to judge people.
- **It is a young program.** Version 0.1.0 works with one photo folder and doesn't read videos. Its commands may still change.

## 11. Try it

You need Python 3.11 to 3.14 and pipx. The [documentation](https://sutanubhowmick.github.io/pypensieve/) shows every
step, also for Windows and Linux.

```bash
pipx install --python python3.14 pypensieve
pensieve
```

The app opens in your browser. It asks for your photo folder, downloads the models, and starts to prepare your photos.

| To do this | In the terminal |
|---|---|
| Open the app | `pensieve` |
| Prepare the photos of a folder | `pensieve index ~/Pictures` |
| Search with words | `pensieve search "a bicycle in the snow"` |

## About this paper

This paper describes pypensieve 0.1.0. I didn't make the two models. RAM++ is the work of Xinyu Huang, Yi-Jie Huang,
Youcai Zhang, Weiwei Tian, Rui Feng, Yuejie Zhang, Yanchun Xie, Yaqian Li and Lei Zhang. CLIP is the work of Alec
Radford and co-authors at OpenAI. My part is how they are combined, made smaller and run
on a laptop. The methods for that are all well known: the geometric mean, the z-score, the cosine and block-wise
rounding.

The photos in this paper are from Wikimedia Commons. Their authors gave them to everyone under CC0. The terms of the
Unsplash Lite Dataset don't allow anyone to publish its photos, so none is shown here. It was used only for the tests, and
only totals are given.

Pensieve is on [GitHub](https://github.com/sutanubhowmick/pypensieve) under the Apache License 2.0. This paper is under
the [Creative Commons Attribution 4.0 licence](https://creativecommons.org/licenses/by/4.0/). It is a white paper and
has not been peer reviewed. The program and this paper were written with the help of Claude, an AI model made by
Anthropic. The author made the design decisions and is responsible for the content.

Pensieve is an independent project. It is not affiliated with or endorsed by Warner Bros. or J.K. Rowling.

## Appendix: how the numbers were made

| Where | Photos | What was done |
|---|---|---|
| Figures 1 to 7, 10 and 15 | 60 demo photos | The released version, with the real models |
| Section 4.5 | 1,998 from Unsplash Lite | 500 captions to choose the mix, 500 others to test it. Original 32-bit models |
| Section 5.3 | The same 1,998 | 30 examples, first five results, marked by hand. Original 32-bit models |
| Figure 9 | 24,996 from Unsplash Lite | About 4,000 random pairs. Original 32-bit RAM++ |
| Section 6.3 | 1,006 from Unsplash Lite | Every photo as an example, 300 descriptions and 10 short captions |
| Figure 11, right | 3 demo photos | Both ways of rounding, applied to the real numbers: 56 places between layers, 113 lists of weights |
| Section 7.5 | Random numbers | 20 captions and 20 examples for each size |

A typical value, in the whole paper, is the middle one: half of the values are smaller and half are larger. It is also
called the **median**.

The "typical error" in figure 11 compares the size of the rounding errors with the size of the numbers. Both sizes are root
mean squares, and the median is taken over the 56 places or the 113 lists. "Same tags" in section 6.3 is the number of tags
that both versions give, divided by the number that at least one of them gives.

Both models run with ONNX Runtime, on the processor. The scripts for the figures and the speed test are in the `scripts`
folder of the [repository](https://github.com/sutanubhowmick/pypensieve). The tests with Unsplash photos need the dataset
itself.

### The photos

The figures show these photos from Wikimedia Commons, all under
[CC0](https://creativecommons.org/publicdomain/zero/1.0/). I cut them to fit.

- [Bicycle 02](https://commons.wikimedia.org/wiki/File:Bicycle_02.jpg) by Shams948
- [Bicycle chain has fallen off, Location-Lakhimpur, Assam](https://commons.wikimedia.org/wiki/File:Bicycle_chain_has_fallen_off,_Location-Lakhimpur,_Assam.jpg) by BhuyanBhaskar
- [Boulder in snowy mountains](https://commons.wikimedia.org/wiki/File:Boulder_in_snowy_mountains.jpg) by AdvaitaMakaranda
- [Brighton beach at sunset 2025-02-27](https://commons.wikimedia.org/wiki/File:Brighton_beach_at_sunset_2025-02-27.jpg) by Andy Li
- [Cable Beach Sunset by Kate Branch](https://commons.wikimedia.org/wiki/File:Cable_Beach_Sunset_by_Kate_Branch.jpg) by Kate Branch Photography
- [Cat Sleeping on Keyboard](https://commons.wikimedia.org/wiki/File:Cat_Sleeping_on_Keyboard.jpg) by Panini!
- [Cat-sleeping-curled-up](https://commons.wikimedia.org/wiki/File:Cat-sleeping-curled-up.jpg) by Sonkiki
- [Chateau Frontenac illuminated at night in Quebec City](https://commons.wikimedia.org/wiki/File:Chateau_Frontenac_illuminated_at_night_in_Quebec_City.jpg) by Wilfredo Rodríguez (Wilfredor)
- [Coffee Cup on Modern Table](https://commons.wikimedia.org/wiki/File:Coffee_Cup_on_Modern_Table.jpg) by Genaro35
- [Cyprus Cat Sleeping](https://commons.wikimedia.org/wiki/File:Cyprus_Cat_Sleeping.jpg) by Panini!
- [Golden Retriever adult](https://commons.wikimedia.org/wiki/File:Golden_Retriever_adult.jpg) by Johan Spaedtke
- [Golden Retriever Chewing A Stick](https://commons.wikimedia.org/wiki/File:Golden_Retriever_Chewing_A_Stick.jpg) by Cheetyuh
- [Golden Retriever shaking off water](https://commons.wikimedia.org/wiki/File:Golden_Retriever_shaking_off_water.jpg) by W.carter
- [Golden retrievers 2](https://commons.wikimedia.org/wiki/File:Golden_retrievers_2.jpg) by Kurt Kaiser
- [Golden retrievers](https://commons.wikimedia.org/wiki/File:Golden_retrievers.jpg) by Kurt Kaiser
- [Happy-afternoon-golden-retriever-yoko (24326853815)](https://commons.wikimedia.org/wiki/File:Happy-afternoon-golden-retriever-yoko_%2824326853815%29.jpg) by www.Pixel.la Free Stock Photos
- [Harbour snowy mountains Rethymno Crete Greece](https://commons.wikimedia.org/wiki/File:Harbour_snowy_mountains_Rethymno_Crete_Greece.jpg) by Jebulon
- [Hong Kong skyscrapers in a night of typhoon](https://commons.wikimedia.org/wiki/File:Hong_Kong_skyscrapers_in_a_night_of_typhoon.jpg) by Wilfredo Rodríguez (Wilfredor)
- [Jersey City night skyline looking northwest](https://commons.wikimedia.org/wiki/File:Jersey_City_night_skyline_looking_northwest.jpg) by Alfred Twu
- [Juan Griego Sunset](https://commons.wikimedia.org/wiki/File:Juan_Griego_Sunset.jpg) by Wilfredo Rodríguez (Wilfredor)
- [Man riding a bicycle in a snowstorm in Quebec city, Quebec, Canada](https://commons.wikimedia.org/wiki/File:Man_riding_a_bicycle_in_a_snowstorm_in_Quebec_city,_Quebec,_Canada.jpg) by Wilfredo Rodríguez (Wilfredor)
- [Moscow, Mazda6 red, Sept 2025 01](https://commons.wikimedia.org/wiki/File:Moscow,_Mazda6_red,_Sept_2025_01.jpg) by Retired electrician
- [New Brighton Beach dog exercise area 09](https://commons.wikimedia.org/wiki/File:New_Brighton_Beach_dog_exercise_area_09.jpg) by Aliceinthealice
- [Palm Tree in Key West, Florida](https://commons.wikimedia.org/wiki/File:Palm_Tree_in_Key_West,_Florida.jpg) by Julian Lupyan
- [Price Building illuminated at night in Quebec City](https://commons.wikimedia.org/wiki/File:Price_Building_illuminated_at_night_in_Quebec_City.jpg) by Wilfredo Rodríguez (Wilfredor)
- [Quezon City skyline at night 10Sep2025](https://commons.wikimedia.org/wiki/File:Quezon_City_skyline_at_night_10Sep2025.jpg) by RFNirmala
- [Red Smart Car Side View Driveway](https://commons.wikimedia.org/wiki/File:Red_Smart_Car_Side_View_Driveway.jpg) by TudorTulok
- [Sleeping cat 2683534](https://commons.wikimedia.org/wiki/File:Sleeping_cat_2683534.jpg) by Abc46224
- [Sleeping white and orange cat](https://commons.wikimedia.org/wiki/File:Sleeping_white_and_orange_cat.jpg) by Jeromi Mikhael
- [Snowy mountain, Elbasan](https://commons.wikimedia.org/wiki/File:Snowy_mountain,_Elbasan.jpg) by DieliAlla
- [Solitary Tree in Snowy Mountain View](https://commons.wikimedia.org/wiki/File:Solitary_Tree_in_Snowy_Mountain_View.jpg) by Beyona355
- [View of Avermaat and Meerskant from a hot air balloon, Zele, 2026](https://commons.wikimedia.org/wiki/File:View_of_Avermaat_and_Meerskant_from_a_hot_air_balloon,_Zele,_2026.jpg) by DimiTalen
- [View of Donkmeer from a hot air balloon, Berlare, 2026 (1)](https://commons.wikimedia.org/wiki/File:View_of_Donkmeer_from_a_hot_air_balloon,_Berlare,_2026_%281%29.jpg) by DimiTalen

## References

1. X. Huang, Y.-J. Huang, Y. Zhang, W. Tian, R. Feng, Y. Zhang, Y. Xie, Y. Li and L. Zhang. Open-Set Image Tagging with
   Multi-Grained Text Supervision (2023). [arXiv:2310.15200](https://arxiv.org/abs/2310.15200)
2. A. Radford et al. Learning Transferable Visual Models From Natural Language Supervision (2021).
   [arXiv:2103.00020](https://arxiv.org/abs/2103.00020)
3. Unsplash. Unsplash Lite Dataset 1.4.1. [unsplash.com/data](https://unsplash.com/data)

<!-- web only -->
## How to cite

> S. Bhowmick. *Pensieve: finding a photo by describing it, on your own computer*. White paper, version 1.0, December
> 2026. [doi.org/10.5281/zenodo.25603270](https://doi.org/10.5281/zenodo.25603270)
<!-- end -->

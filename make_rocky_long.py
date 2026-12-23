"""Rocky LONG video (9-10 min, 16:9) - test mode, daily Shorts untouched.

Original Bangla adventure in 5 chapters (hook, problem, journey, climax,
moral), ~1250-1400 narration words, ~32 scene images (each reused with two
camera moves/crops to keep image cost low), Bengali edge-tts voice with
gTTS fallback, burned Bengali captions (PIL, raqm shaping), soft synthesized
music ducked under the voice. Pollinations retry -> placeholder fallback;
no watermark stripping; secrets only from environment.

Honest limit: AI scene stills + camera movement, not true character
animation or lip-sync; Rocky's look is locked by description + seed family
but may vary slightly scene to scene.
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.parse

import requests
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
TITLE = "রকি আর হারিয়ে যাওয়া নদীর গান"
CHAPTERS = ["hook", "problem", "journey", "climax", "moral"]
EDGE_VOICES = ["bn-IN-BashkarNeural", "bn-IN-TanishaaNeural",
               "bn-BD-PradeepNeural", "bn-BD-NabanitaNeural"]

ROCKY_LOCK = (
    "Rocky, the same cute chibi 3D cartoon boy explorer in every scene: "
    "big round head, very short neat wavy black hair (not long hair), "
    "big expressive brown eyes, olive green utility jacket over black "
    "t-shirt, brown backpack, holding up a shiny round brass compass in "
    "one hand, khaki shorts, brown boots"
)
STYLE_3D = (
    "Pixar-style 3D animated movie render, cute chibi characters, soft "
    "cinematic lighting, vivid saturated colours, highly detailed, "
    "wide 16:9 composition, full scene with depth, NOT a photograph, "
    "NOT realistic human, NOT 2D cartoon, NOT anime, no text, no "
    "letters, no watermark, no logo"
)

# (chapter, narration_bn, image_prompt_en, camera)
SCENES = [
 ("hook", "সেদিন ভোরে রকি ঘুম থেকে উঠেই শুনল, গ্রামের পাশের নদীটা একদম চুপ করে গেছে। যে নদীর কলকল শব্দে প্রতিদিন সকাল হতো, আজ সেখানে শুধু নীরবতা। রকি তার পিতলের কম্পাসটা হাতে নিয়ে জানালার বাইরে তাকাল।", "Rocky waking at dawn in a cozy village room, looking out a window at a silent river, golden morning light", "push_in"),
 ("hook", "মা বললেন, নদীর গান হারিয়ে গেলে গ্রামের মাছ, পাখি আর ফসল, সবাই কষ্ট পাবে। রকি ব্যাগটা কাঁধে তুলে নিল। সে বলল, আমি খুঁজে আনব নদীর গান, যেখানেই লুকিয়ে থাকুক না কেন।", "Rocky with backpack saying goodbye to his mother at a village cottage door, determined smile", "pan_right"),
 ("hook", "নদীর ধারে গিয়ে রকি দেখল, জল আছে কিন্তু স্রোত নেই, ঢেউ নেই, মাছেরা চুপচাপ ভেসে আছে। একটা ছোট্ট কচ্ছপ ধীরে ধীরে এসে বলল, রকি, গতরাতে পাহাড়ের দিক থেকে একটা অদ্ভুত শব্দ এসেছিল।", "Rocky kneeling by a still river talking to a small cute turtle, fish floating quietly", "push_in"),
 ("hook", "কচ্ছপটা আরও বলল, শব্দটার পর থেকেই নদী গান ভুলে গেছে। রকির কম্পাসের কাঁটা তখন কাঁপতে কাঁপতে পাহাড়ের দিকেই ইশারা করছিল। রকি বুঝল, তার অভিযান শুরু হয়ে গেছে।", "close-up of Rocky holding a glowing brass compass, needle pointing to misty mountains, turtle beside him", "push_in"),
 ("problem", "গ্রামের বুড়ো জেলেদাদু বললেন, পাহাড়ের গুহায় থাকে গানচোর বাতাস, সে সুন্দর শব্দ চুরি করে বোতলে ভরে রাখে। কিন্তু সেখানে যাওয়ার পথ কেউ জানে না, কারণ জঙ্গল প্রতিদিন পথ বদলে দেয়।", "old fisherman with white beard telling Rocky a story by fishing boats, worried villagers behind", "pan_left"),
 ("problem", "রকি ভয় পেল না। সে ব্যাগে নিল শুকনো খাবার, জলের বোতল, একটা ছোট্ট বাঁশি আর মায়ের দেওয়া লাল রুমাল। তারপর সে জঙ্গলের মুখে দাঁড়িয়ে গভীর শ্বাস নিল।", "Rocky packing a brown backpack with food, water bottle, small flute and red scarf, forest entrance ahead", "pull_out"),
 ("problem", "জঙ্গলে ঢুকতেই গাছগুলো ফিসফিস করে উঠল, ফিরে যাও, ফিরে যাও। রকি হেসে বলল, আমি কারো ক্ষতি করতে আসিনি, আমি শুধু নদীর গানটা ফিরিয়ে নিতে এসেছি। গাছেরা তখন চুপ করে পথ ছেড়ে দিল।", "Rocky walking into a magical whispering forest, tall trees bending, fireflies around", "push_in"),
 ("problem", "হঠাৎ ঝোপের আড়াল থেকে লাফ দিয়ে এল একটা ছোট্ট খরগোশ। তার পায়ে কাঁটা বিঁধে ছিল, চোখে জল। রকি বসে যত্ন করে কাঁটাটা বের করে লাল রুমাল দিয়ে পা বেঁধে দিল।", "Rocky gently helping a small injured rabbit in the forest, bandaging its foot with a red scarf", "push_in"),
 ("journey", "খরগোশটা বলল, আমার নাম টুকটুকি। তুমি আমার উপকার করলে, আমিও তোমাকে পথ দেখাব। জঙ্গলের পথ প্রতিদিন বদলায়, কিন্তু যারা মন দিয়ে শোনে, তারা ঠিক পথ খুঁজে পায়।", "cute rabbit hopping ahead guiding Rocky along a winding forest path, sunbeams through trees", "pan_right"),
 ("journey", "টুকটুকি রকিকে নিয়ে গেল একটা পুরনো পাথরের সেতুর কাছে। সেতুর নিচে শুকনো খাল, আর সেতুর মাঝখানে বসে আছে একটা বড় প্যাঁচা। প্যাঁচা বলল, পার হতে হলে আমার ধাঁধার উত্তর দিতে হবে।", "Rocky and rabbit before an old stone bridge, a big wise owl sitting in the middle", "pull_out"),
 ("journey", "প্যাঁচা জিজ্ঞেস করল, কোন জিনিসটা দিলে কমে না, বরং বেড়ে যায়? রকি একটু ভেবে হেসে বলল, ভালোবাসা আর জ্ঞান। প্যাঁচার চোখ ঝলমল করে উঠল, সে ডানা মেলে সেতুর পথ ছেড়ে দিল।", "wise owl spreading wings happily, Rocky smiling on the stone bridge, rabbit beside him", "push_in"),
 ("journey", "সেতু পেরিয়ে তারা পৌঁছল রঙিন ফুলের মাঠে। সেখানে প্রজাপতিরা উড়ছিল, কিন্তু তাদের ডানায় কোনো রঙ ছিল না। টুকটুকি বলল, গানচোর বাতাস শুধু শব্দ নয়, রঙও চুরি করতে শুরু করেছে।", "Rocky in a flower meadow with pale colourless butterflies, worried expression", "pan_left"),
 ("journey", "রকি তার ছোট্ট বাঁশিটা বের করে একটা মিষ্টি সুর বাজাল। সেই সুর শুনে প্রজাপতিদের ডানায় আস্তে আস্তে রঙ ফিরতে লাগল। রকি বুঝল, গান মানেই শুধু শব্দ নয়, গান মানেই প্রাণ।", "Rocky playing a small flute in a meadow, butterflies regaining bright colours around him", "push_in"),
 ("journey", "মাঠের শেষে ছিল একটা ছোট্ট পাহাড়ি ঝরনা, সেটাও চুপ করে ছিল। রকি ঝরনার পাথরে হাত রাখতেই পাথরটা কেঁপে উঠল। যেন ঝরনাটা বলতে চাইছে, আমাকে বাঁচাও, আমার গানও চুরি হয়ে গেছে।", "Rocky touching a silent mountain waterfall rock, rabbit watching, mist around", "push_in"),
 ("journey", "সন্ধ্যা নামতেই জঙ্গল অন্ধকার হয়ে গেল। টুকটুকি ভয়ে রকির ব্যাগের পাশে গুটিয়ে বসল। তখনই জোনাকিরা দল বেঁধে এসে তাদের চারপাশে আলোর বৃত্ত বানিয়ে দিল, যেন ছোট্ট ছোট্ট তারা নেমে এসেছে।", "Rocky and rabbit in dark forest surrounded by a glowing circle of fireflies", "pull_out"),
 ("journey", "জোনাকিদের আলোয় রকি দেখল, মাটিতে বড় বড় পায়ের ছাপ পাহাড়ের গুহার দিকে গেছে। সে বলল, এই ছাপ ধরেই এগোতে হবে। টুকটুকি মাথা নেড়ে বলল, আমি তোমার সঙ্গেই আছি, ভয় পেয়ো না।", "Rocky following big footprints on forest ground by firefly light, rabbit hopping beside", "pan_right"),
 ("journey", "পথে তারা পেল একটা ভাঙা কাঠের ঘর, সেখানে থাকত এক বৃদ্ধা দিদা। দিদা বললেন, গানচোর বাতাস আসলে খুব একা, তাই সে অন্যের গান চুরি করে। একাকীত্বই তার সবচেয়ে বড় অসুখ।", "kind old grandmother at a wooden cottage telling Rocky and rabbit a secret, warm lantern light", "push_in"),
 ("journey", "দিদা রকিকে একটা ছোট্ট মাটির প্রদীপ দিলেন। তিনি বললেন, গুহার অন্ধকারে এই আলো তোমাকে পথ দেখাবে, কিন্তু মনে রেখো, রাগ দিয়ে গান ফেরানো যায় না, ফেরানো যায় মন দিয়ে।", "old grandmother giving Rocky a small clay lamp, Rocky holding it carefully, rabbit watching", "push_in"),
 ("journey", "পরদিন সকালে রকি আর টুকটুকি পাহাড়ে উঠতে শুরু করল। পথ ছিল খাড়া আর পিচ্ছিল, মেঘ এসে বারবার চোখ ঢেকে দিচ্ছিল। তবু রকি থামল না, কারণ গ্রামের নদী তার জন্য অপেক্ষা করছিল।", "Rocky and rabbit climbing a steep misty mountain path, village far below", "pull_out"),
 ("journey", "পাহাড়ের মাঝপথে একটা বড় পাথর গড়িয়ে এসে পথ আটকে দিল। রকি একা ঠেলে পারল না। তখন টুকটুকি, জোনাকি আর প্রজাপতিরা সবাই মিলে সাহায্য করল, আর পাথরটা আস্তে আস্তে সরে গেল।", "Rocky pushing a big boulder on mountain path helped by rabbit, fireflies and butterflies", "pan_left"),
 ("climax", "অবশেষে তারা পৌঁছল গানচোর বাতাসের গুহার মুখে। গুহার ভেতর থেকে আসছিল হাজারো বোতলের টুংটাং শব্দ। প্রতিটা বোতলে বন্দি ছিল একটা করে চুরি করা গান, একটা করে হাসি, একটা করে সুর।", "Rocky and rabbit at a dark mountain cave entrance, glowing bottles visible inside", "push_in"),
 ("climax", "রকি প্রদীপটা জ্বালিয়ে গুহায় ঢুকল। দেয়াল জুড়ে সারি সারি বোতল, কোনোটায় নদীর গান, কোনোটায় পাখির ডাক, কোনোটায় শিশুর হাসি। টুকটুকি ফিসফিস করে বলল, এত গান এখানে বন্দি!", "Rocky holding a clay lamp inside a cave full of glowing song bottles on shelves", "pan_right"),
 ("climax", "হঠাৎ ঠান্ডা বাতাসের ঝাপটা এসে প্রদীপটা নিভিয়ে দিল। অন্ধকারে গম্ভীর গলা শোনা গেল, কে এসেছে আমার গুহায়? আমার গান নিতে এলে ফিরে যেতে পারবে না। রকির বুক ধুকপুক করে উঠল।", "dark cave, cold wind blowing out Rocky's lamp, shadowy wind spirit appearing", "push_in"),
 ("climax", "রকি ভয়ে পিছিয়ে গেল না। সে বলল, আমি গান চুরি করতে আসিনি, আমি গান ফিরিয়ে দিতে এসেছি। আর তোমার জন্য আমি নিজের একটা গান এনেছি, যেটা শুধু তোমারই হবে।", "Rocky bravely facing a swirling wind spirit in the cave, rabbit behind him", "push_in"),
 ("climax", "গানচোর বাতাস থমকে গেল। কেউ কোনোদিন তাকে গান উপহার দেয়নি। রকি তার বাঁশি বের করে সবচেয়ে মিষ্টি সুরটা বাজাতে শুরু করল, যে সুরটা সে মায়ের কাছ থেকে শিখেছিল।", "Rocky playing flute for a surprised wind spirit in a glowing cave, music notes in air", "pull_out"),
 ("climax", "বাঁশির সুরে গুহার বোতলগুলো কাঁপতে লাগল, তারপর একটা একটা করে ঢাকনা খুলে গেল। নদীর গান, পাখির ডাক, ঝরনার শব্দ, সব মুক্ত হয়ে বাতাসে ভেসে বাইরে ছুটে গেল।", "glowing bottles opening in cave, streams of musical light flying out, Rocky playing flute", "pan_left"),
 ("climax", "গানচোর বাতাসের চোখে তখন জল। সে বলল, আমি একা ছিলাম বলেই গান চুরি করতাম। আজ থেকে আমি আর চুরি করব না, আমি গান পৌঁছে দেব সবার কাছে, বাতাসের ডানায় করে।", "gentle wind spirit smiling with tears, Rocky and rabbit smiling back, light filling cave", "push_in"),
 ("climax", "বাতাস তখন রকি আর টুকটুকিকে তার পিঠে তুলে নিল। তারা মেঘের উপর দিয়ে উড়ে চলল গ্রামের দিকে, সঙ্গে হাজারো মুক্ত গান। নিচে নদীটা আবার ঝলমল করে উঠছিল।", "Rocky and rabbit riding on a friendly wind spirit above clouds, musical light streams around", "pull_out"),
 ("moral", "গ্রামে পৌঁছতেই নদী আবার কলকল করে গান গাইতে শুরু করল। মাছেরা লাফ দিল, পাখিরা ডাকল, জেলেদাদু হেসে উঠলেন। মা রকিকে জড়িয়ে ধরে বললেন, তুই শুধু গান ফেরাসনি, তুই মন জয় করেছিস।", "happy village by a sparkling singing river, Rocky hugged by mother, villagers celebrating", "pan_right"),
 ("moral", "টুকটুকি এখন গ্রামেরই বন্ধু, প্রতিদিন নদীর ধারে খেলে। আর গানচোর বাতাস এখন গানবন্ধু বাতাস, সে প্রতিদিন সকালে গ্রামের গান পৌঁছে দেয় দূরের পাহাড়ে, আবার পাহাড়ের গান আনে গ্রামে।", "rabbit playing by river, friendly wind carrying musical notes over village at sunset", "pull_out"),
 ("moral", "রকি সেদিন শিখল, ভয় বা রাগ দিয়ে সব সমস্যা মেটে না। অনেক সময় একটু ভালোবাসা, একটু ধৈর্য আর একটা মিষ্টি গানই যথেষ্ট। যাকে সবাই ভয় পায়, তার মনেও লুকিয়ে থাকতে পারে একাকীত্ব।", "Rocky sitting by river at golden sunset with compass, thoughtful happy smile, rabbit beside", "push_in"),
 ("moral", "তাই বন্ধুরা, কেউ খারাপ আচরণ করলে আগে ভাবো, তার মনে কোনো কষ্ট আছে কি না। সাহায্যের হাত বাড়িয়ে দিলে শত্রুও বন্ধু হয়ে যায়। রকির পরের অভিযানে আবার দেখা হবে, ততদিন ভালো থেকো।", "Rocky waving goodbye by the river at sunset, village and mountains behind, warm colours", "pull_out"),
]


# Extra narration line per scene (total narration 1250-1400 words).
EXTRA = [
 "পাখিরা গাছের ডালে বসে অবাক হয়ে নদীর দিকে তাকিয়ে ছিল, কেউ কোনো শব্দ করছিল না।",
 "মা তার কপালে হাত রেখে বললেন, সাবধানে যাস, আর মন দিয়ে সবার কথা শুনিস।",
 "কচ্ছপটার চোখে ছিল দুশ্চিন্তা, কারণ নদীর গান ছাড়া তার ঘুমও আসছিল না কদিন ধরে।",
 "দূরে পাহাড়ের মাথায় তখন হালকা মেঘ জমছিল, যেন কেউ সেখানে লুকিয়ে অপেক্ষা করছে।",
 "জেলেদাদুর কথা শুনে গ্রামের সবাই চুপ করে গেল, শুধু রকির চোখে ছিল দৃঢ় প্রতিজ্ঞা।",
 "ব্যাগটা কাঁধে নিতেই রকির মনে হল, আজকের দিনটা তার জীবনের সবচেয়ে বড় দিন হতে চলেছে।",
 "গাছের পাতায় পাতায় তখন শিশির ঝলমল করছিল, আর পথটা আস্তে আস্তে পরিষ্কার হয়ে উঠল।",
 "খরগোশটা প্রথমে ভয় পেয়েছিল, কিন্তু রকির নরম গলা শুনে সে শান্ত হয়ে গেল।",
 "টুকটুকির কান দুটো খাড়া হয়ে উঠল, সে বলল, পথ আমি চিনি, তুমি শুধু আমার পেছনে এসো।",
 "প্যাঁচাটার গলা ছিল গম্ভীর, কিন্তু চোখ দুটোতে ছিল দুষ্টুমির হাসি, যেন সে উত্তরটা জানত।",
 "টুকটুকি লাফ দিয়ে উঠল খুশিতে, আর প্যাঁচা বলল, বুদ্ধির সঙ্গে মন থাকলেই পথ খুলে যায়।",
 "ফুলগুলোও যেন মাথা নিচু করে ছিল, কারণ গান ছাড়া তাদের রঙও ফিকে হয়ে যাচ্ছিল।",
 "প্রজাপতিরা রকির চারপাশে ঘুরে ঘুরে নাচতে লাগল, যেন তারা ধন্যবাদ জানাচ্ছে তাদের নিজের ভাষায়।",
 "ঝরনার জল ঠান্ডা ছিল, কিন্তু সেই ঠান্ডায় ছিল একটা অদ্ভুত কষ্টের ছোঁয়া, রকি তা টের পেল।",
 "জোনাকিদের আলোয় টুকটুকির ভয় কেটে গেল, সে রকির পাশে বসে গল্প শুনতে লাগল।",
 "পায়ের ছাপগুলো ছিল অনেক বড়, কিন্তু রকি ভাবল, বড় মানেই খারাপ নয়, আগে জানতে হবে।",
 "দিদার ঘরে ছিল শুকনো ফুলের গন্ধ আর পুরনো দিনের অনেক গল্প, রকি মন দিয়ে শুনল।",
 "প্রদীপটা হাতে নিয়ে রকি প্রতিজ্ঞা করল, সে রাগ নয়, ভালোবাসা দিয়েই গান ফিরিয়ে আনবে।",
 "টুকটুকি মাঝে মাঝে পেছনে তাকিয়ে গ্রামটা দেখছিল, তারপর আবার সাহস করে এগিয়ে যাচ্ছিল।",
 "পাথরটা সরতেই সবাই হাঁফ ছেড়ে বাঁচল, আর রকি বুঝল, একসঙ্গে কাজ করলে কঠিনও সহজ হয়।",
 "গুহার মুখে ঠান্ডা হাওয়া বইছিল, আর ভেতর থেকে ভেসে আসছিল বন্দি গানের ক্ষীণ সুর।",
 "কোনো বোতলে ছিল মায়ের ঘুমপাড়ানি গান, কোনোটায় ছিল বৃষ্টির শব্দ, রকির মন খারাপ হয়ে গেল।",
 "টুকটুকি রকির পায়ের কাছে গুটিয়ে বসল, কিন্তু রকি তাকে সাহস দিয়ে বলল, ভয় পেয়ো না।",
 "গানচোর বাতাস অবাক হয়ে তাকিয়ে রইল, এমন কথা সে আগে কোনোদিন শোনেনি কারো মুখে।",
 "বাঁশির সুরটা ছিল নরম আর মিষ্টি, যেন মায়ের কোলে মাথা রেখে শোনা কোনো পুরনো গান।",
 "মুক্ত গানগুলো আকাশে উঠে তারা হয়ে ঝলমল করতে লাগল, তারপর ছড়িয়ে পড়ল চারদিকে।",
 "বাতাসের গলা তখন আর গম্ভীর ছিল না, ছিল নরম আর কৃতজ্ঞ, যেন সে নতুন বন্ধু পেয়েছে।",
 "মেঘের উপর থেকে গ্রামটা দেখাচ্ছিল ছোট্ট একটা ছবির মতো, নদীটা ছিল রুপোলি ফিতের মতো।",
 "গ্রামের শিশুরা নদীর ধারে নাচতে লাগল, আর বুড়োরা হাসিমুখে সেই গান শুনতে লাগলেন।",
 "প্রতিদিন সকালে বাতাসের সঙ্গে এখন ভেসে আসে পাহাড়ের গান, আর গ্রাম জেগে ওঠে হাসিমুখে।",
 "রকি তার কম্পাসটা বুকে চেপে ধরল, কারণ আজ সে শিখেছে, সাহস মানেই শুধু শক্তি নয়।",
 "আর মনে রেখো, ছোট্ট একটা ভালো কাজও বদলে দিতে পারে অনেকের জীবন, ঠিক রকির মতো।",
]
SCENES = [(c, n + " " + e, p, cam) for (c, n, p, cam), e in zip(SCENES, EXTRA)]


def word_count():
    return sum(len(s[1].split()) for s in SCENES)


def scene_prompt(scene):
    return f"{ROCKY_LOCK}, hero shot, clearly visible: {scene[2]}, {STYLE_3D}"


def plan_durations(voice_durs, pause=0.6):
    """Scene duration = voice + pause; total is the video length."""
    return [max(d + pause, 4.0) for d in voice_durs]


def placeholder_image(path, index):
    sky = [(0.35, 0.6, 0.9), (0.9, 0.6, 0.35), (0.2, 0.3, 0.6)][index % 3]
    ground = (0.2, 0.5, 0.25)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)],
               fill=tuple(int(255 * (sky[i] * (1 - t) + ground[i] * t)) for i in range(3)))
    d.ellipse([W * 0.78, 60, W * 0.78 + 110, 170], fill=(255, 220, 120, 255))
    for k, base in enumerate([0.62, 0.76, 0.88]):
        pts = [(0, H)] + [(x, H * base + ((x // 90 + k * 3 + index) % 3 - 1) * 35)
                          for x in range(0, W + 90, 90)] + [(W, H)]
        d.polygon(pts, fill=tuple(int(255 * c) for c in ground) + (110 + k * 55,))
    img.save(path, "JPEG", quality=90)
    return path


def fetch_image(prompt, path, seed, deadline):
    """Pollinations (key if set, else anon) with retry; True if real image."""
    key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    enc = urllib.parse.quote(prompt)
    for attempt in range(4):
        if time.time() > deadline:
            return False
        try:
            params = f"width={W}&height={H}&seed={seed}&nologo=true&model=flux"
            if key:
                url = f"https://gen.pollinations.ai/image/{enc}?{params}"
                headers = {"Authorization": f"Bearer {key}"}
            else:
                url = f"https://image.pollinations.ai/prompt/{enc}?{params}"
                headers = {}
            r = requests.get(url, headers=headers, timeout=150)
            if r.status_code == 200 and "image" in r.headers.get("content-type", "") \
                    and len(r.content) > 10000:
                with open(path, "wb") as f:
                    f.write(r.content)
                Image.open(path).convert("RGB").save(path, "JPEG", quality=92)
                return True
            print(f"WARN: image HTTP {r.status_code} try {attempt+1}")
        except Exception as e:
            print("WARN: image", str(e)[:150])
        time.sleep(min(12 * (attempt + 1), 45))
    return False


def fetch_images(work, offline=False, deadline_min=35):
    os.makedirs(f"{work}/images", exist_ok=True)
    paths, real = [], 0
    deadline = time.time() + deadline_min * 60
    for i, sc in enumerate(SCENES, 1):
        p = f"{work}/images/scene_{i:02d}.jpg"
        ok = False
        if not offline and os.path.exists(p) and os.path.getsize(p) > 10000:
            ok = True  # resume: ager real image reuse
        elif not offline:
            ok = fetch_image(scene_prompt(sc), p, 7200 + i * 13, deadline)
            time.sleep(6)  # anon rate-limit respect
        if ok:
            real += 1
            print(f"OK: image {i}/{len(SCENES)} real")
        else:
            placeholder_image(p, i)
            print(f"WARN: image {i} placeholder")
        paths.append(p)
    print(f"INFO: real images {real}/{len(SCENES)}")
    return paths, real


async def _edge(text, path, voice):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate="-4%").save(path)


def make_voice(work):
    """Per-scene Bengali voice: edge-tts, then gTTS, then silence."""
    os.makedirs(f"{work}/audio", exist_ok=True)
    paths = [f"{work}/audio/scene_{i:02d}.mp3" for i in range(1, len(SCENES) + 1)]
    for v in EDGE_VOICES:
        try:
            asyncio.run(_edge(SCENES[0][1], paths[0], v))
            if os.path.getsize(paths[0]) > 1000:
                for sc, p in zip(SCENES[1:], paths[1:]):
                    asyncio.run(_edge(sc[1], p, v))
                print("OK: edge voice", v)
                return paths, f"edge:{v}"
        except Exception as e:
            print("WARN: edge", v, str(e)[:150])
    try:
        from gtts import gTTS
        for sc, p in zip(SCENES, paths):
            gTTS(text=sc[1], lang="bn").save(p)
            # gTTS onek slow (~100 wpm); atempo diye 9-10 min-e rakhi
            tmp = p + ".tmp.mp3"
            subprocess.run(["ffmpeg", "-y", "-i", p, "-filter:a",
                            "atempo=1.25", tmp], capture_output=True)
            if os.path.exists(tmp) and os.path.getsize(tmp) > 1000:
                os.replace(tmp, p)
        print("OK: gTTS voice")
        return paths, "gtts"
    except Exception as e:
        print("WARN: gTTS fail", str(e)[:150])
    for p in paths:  # last resort: 14s silence per scene
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=24000:cl=mono", "-t", "14", p],
                       capture_output=True)
    return paths, "silence"


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def font(size):
    for p in ("/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf",
              "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wrap(text, fnt, max_w, draw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        if draw.textlength(t, font=fnt) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def caption_png(text, path, title=None):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fnt = font(34)
    lines = wrap(text, fnt, W - 160, d)[-3:]
    bh = len(lines) * 46 + 28
    d.rounded_rectangle([60, H - bh - 26, W - 60, H - 26], 18, fill=(0, 0, 0, 165))
    y = H - bh - 12
    for ln in lines:
        x = (W - d.textlength(ln, font=fnt)) / 2
        d.text((x, y), ln, font=fnt, fill=(255, 255, 255, 255))
        y += 46
    if title:
        tf = font(54)
        tw = d.textlength(title, font=tf)
        d.rounded_rectangle([(W - tw) / 2 - 30, 36, (W + tw) / 2 + 30, 122],
                            20, fill=(0, 0, 0, 150))
        d.text(((W - tw) / 2, 50), title, font=tf, fill=(255, 225, 130, 255))
    img.save(path)
    return path


def camera_vf(camera, frames, second=False):
    """Two different moves per image: first half / second half crop."""
    if second:
        camera = {"push_in": "pan_right", "pull_out": "pan_left",
                  "pan_left": "push_in", "pan_right": "pull_out"}.get(camera, "pan_right")
    if camera == "pull_out":
        z, x, y = f"max(1.18-0.18*on/{frames},1.0)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif camera == "pan_left":
        z, x, y = "1.12", f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-(ih/zoom/2)"
    elif camera == "pan_right":
        z, x, y = "1.12", f"(iw-iw/zoom)*(on/{frames})", "ih/2-(ih/zoom/2)"
    else:
        z, x, y = f"min(1+0.18*on/{frames},1.18)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    return (f"scale=1600:900:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1600:900,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS}")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit(1)
    return r


def render(work, images, voices, out):
    os.makedirs(f"{work}/clips", exist_ok=True)
    durs = plan_durations([duration(v) for v in voices])
    clips, chapters, t = [], [], 0.0
    for i, (sc, img, voice, dur) in enumerate(zip(SCENES, images, voices, durs), 1):
        if not chapters or chapters[-1][1] != sc[0]:
            chapters.append((t, sc[0]))
        cap = caption_png(sc[1], f"{work}/clips/cap_{i:02d}.png",
                          title=TITLE if i == 1 else None)
        half = dur / 2
        parts = []
        for k, second in enumerate([False, True]):
            frames = max(int(round(half * FPS)), 2)
            part = f"{work}/clips/part_{i:02d}_{k}.mp4"
            run(["ffmpeg", "-y", "-i", img, "-vf",
                 camera_vf(sc[3], frames, second),
                 "-frames:v", str(frames), "-c:v", "libx264", "-preset",
                 "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                 "-r", str(FPS), part])
            parts.append(part)
        clip = f"{work}/clips/clip_{i:02d}.mp4"
        run(["ffmpeg", "-y", "-i", parts[0], "-i", parts[1], "-i", cap,
             "-i", voice, "-filter_complex",
             "[0:v][1:v]concat=n=2:v=1:a=0[base];[base][2:v]overlay=0:0[v];"
             "[3:a]apad,atrim=0:" + f"{dur:.2f}" + "[a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset",
             "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(FPS),
             "-c:a", "aac", "-ar", "44100", "-t", f"{dur:.2f}", clip])
        clips.append(clip)
        t += dur
        print(f"OK: clip {i}/{len(SCENES)} {dur:.1f}s ({sc[0]})")
    with open(f"{work}/clips/list.txt", "w") as f:
        for c in clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    raw = f"{work}/long_raw.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i",
         f"{work}/clips/list.txt", "-c", "copy", raw])
    # Soft pad music, ducked under voice via sidechain.
    total = duration(raw)
    run(["ffmpeg", "-y", "-i", raw, "-f", "lavfi", "-i",
         "aevalsrc=0.05*sin(2*PI*261.6*t)+0.04*sin(2*PI*329.6*t)+"
         "0.035*sin(2*PI*392*t):s=44100",
         "-filter_complex",
         "[1:a]atrim=0:" + f"{total:.2f}" + ",afade=t=in:d=3,"
         f"afade=t=out:st={max(total-4,0):.2f}:d=4[mus];"
         "[mus][0:a]sidechaincompress=threshold=0.02:ratio=8:attack=50:"
         "release=600[duck];[0:a][duck]amix=inputs=2:duration=first:"
         "normalize=0,loudnorm=I=-14:TP=-1.5[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "160k", "-movflags", "+faststart", out])
    print(f"DONE {out} {duration(out):.1f}s")
    return chapters, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default="rocky_long.mp4")
    ap.add_argument("--work", default="long_work")
    args = ap.parse_args()
    print(f"INFO: scenes {len(SCENES)} words {word_count()}")
    images, real = fetch_images(args.work, offline=args.offline)
    voices, vkind = make_voice(args.work)
    chapters, total = render(args.work, images, voices, args.out)
    meta = {"title": TITLE, "duration_s": round(total, 1),
            "scenes": len(SCENES), "words": word_count(),
            "real_images": real, "voice": vkind,
            "chapters": [{"at_s": round(a, 1), "name": b} for a, b in chapters]}
    with open(f"{args.work}/long_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()

import asyncio
import os
from dotenv import load_dotenv
from app.db import init_db
from app.models import Song, Stems

# Load env to get connection string
load_dotenv()

# Paste the JSON array output from upload_to_azure.py here
SONGS_DATA = [
    {
        "id": "21_pilots__stressed_out",
        "title": "Stressed Out",
        "artist": "21 Pilots",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/21_pilots__stressed_out/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/21_pilots__stressed_out/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/21_pilots__stressed_out/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/21_pilots__stressed_out/other.mp3"
        }
    },
    {
        "id": "aha__take_on_me",
        "title": "Take On Me",
        "artist": "A-Ha",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/aha__take_on_me/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/aha__take_on_me/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/aha__take_on_me/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/aha__take_on_me/other.mp3"
        }
    },
    {
        "id": "arctic_monkeys__505",
        "title": "505",
        "artist": "Arctic Monkeys",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/arctic_monkeys__505/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/arctic_monkeys__505/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/arctic_monkeys__505/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/arctic_monkeys__505/other.mp3"
        }
    },
    {
        "id": "ariana_grande__7_rings",
        "title": "7 Rings",
        "artist": "Ariana Grande",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/ariana_grande__7_rings/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/ariana_grande__7_rings/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/ariana_grande__7_rings/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/ariana_grande__7_rings/other.mp3"
        }
    },
    {
        "id": "artic_monkeys__do_i_wanna_know",
        "title": "Do I Wanna Know",
        "artist": "Artic Monkeys",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__do_i_wanna_know/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__do_i_wanna_know/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__do_i_wanna_know/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__do_i_wanna_know/other.mp3"
        }
    },
    {
        "id": "artic_monkeys__i_wanna_be_yours",
        "title": "I Wanna Be Yours",
        "artist": "Artic Monkeys",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__i_wanna_be_yours/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__i_wanna_be_yours/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__i_wanna_be_yours/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/artic_monkeys__i_wanna_be_yours/other.mp3"
        }
    },
    {
        "id": "avicii__wake_me_up",
        "title": "Wake Me Up",
        "artist": "Avicii",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/avicii__wake_me_up/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/avicii__wake_me_up/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/avicii__wake_me_up/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/avicii__wake_me_up/other.mp3"
        }
    },
    {
        "id": "benson_boone__beautiful_things",
        "title": "Beautiful Things",
        "artist": "Benson Boone",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/benson_boone__beautiful_things/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/benson_boone__beautiful_things/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/benson_boone__beautiful_things/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/benson_boone__beautiful_things/other.mp3"
        }
    },
    {
        "id": "billie_eilish__bad_guy",
        "title": "Bad Guy",
        "artist": "Billie Eilish",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__bad_guy/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__bad_guy/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__bad_guy/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__bad_guy/other.mp3"
        }
    },
    {
        "id": "billie_eilish__birds_of_a_feather",
        "title": "Birds Of A Feather",
        "artist": "Billie Eilish",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__birds_of_a_feather/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__birds_of_a_feather/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__birds_of_a_feather/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish__birds_of_a_feather/other.mp3"
        }
    },
    {
        "id": "billie_eilish_khalid__lovely",
        "title": "Lovely",
        "artist": "Billie Eilish, Khalid",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish_khalid__lovely/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish_khalid__lovely/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish_khalid__lovely/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/billie_eilish_khalid__lovely/other.mp3"
        }
    },
    {
        "id": "bruno_mars__just_the_way_you_are",
        "title": "Just The Way You Are",
        "artist": "Bruno Mars",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__just_the_way_you_are/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__just_the_way_you_are/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__just_the_way_you_are/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__just_the_way_you_are/other.mp3"
        }
    },
    {
        "id": "bruno_mars__locked_out_of_heaven",
        "title": "Locked Out Of Heaven",
        "artist": "Bruno Mars",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__locked_out_of_heaven/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__locked_out_of_heaven/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__locked_out_of_heaven/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__locked_out_of_heaven/other.mp3"
        }
    },
    {
        "id": "bruno_mars__thats_what_i_like",
        "title": "Thats What I Like",
        "artist": "Bruno Mars",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__thats_what_i_like/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__thats_what_i_like/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__thats_what_i_like/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/bruno_mars__thats_what_i_like/other.mp3"
        }
    },
    {
        "id": "camilla_cabello_shawn_mendes__senorita",
        "title": "Senorita",
        "artist": "Camilla Cabello, Shawn Mendes",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/camilla_cabello_shawn_mendes__senorita/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/camilla_cabello_shawn_mendes__senorita/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/camilla_cabello_shawn_mendes__senorita/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/camilla_cabello_shawn_mendes__senorita/other.mp3"
        }
    },
    {
        "id": "coldplay__the_scientist",
        "title": "The Scientist",
        "artist": "Coldplay",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__the_scientist/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__the_scientist/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__the_scientist/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__the_scientist/other.mp3"
        }
    },
    {
        "id": "coldplay__viva_la_vida",
        "title": "Viva La Vida",
        "artist": "Coldplay",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__viva_la_vida/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__viva_la_vida/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__viva_la_vida/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__viva_la_vida/other.mp3"
        }
    },
    {
        "id": "coldplay__yellow",
        "title": "Yellow",
        "artist": "Coldplay",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__yellow/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__yellow/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__yellow/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/coldplay__yellow/other.mp3"
        }
    },
    {
        "id": "coldplay_the_chainsmokers__something_just_like_this",
        "title": "Something Just Like This",
        "artist": "Coldplay, The Chainsmokers",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/coldplay_the_chainsmokers__something_just_like_this/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/coldplay_the_chainsmokers__something_just_like_this/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/coldplay_the_chainsmokers__something_just_like_this/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/coldplay_the_chainsmokers__something_just_like_this/other.mp3"
        }
    },
    {
        "id": "dj_snake_justin_bieber__let_me_love_you",
        "title": "Let Me Love You",
        "artist": "Dj Snake, Justin Bieber",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/dj_snake_justin_bieber__let_me_love_you/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/dj_snake_justin_bieber__let_me_love_you/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/dj_snake_justin_bieber__let_me_love_you/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/dj_snake_justin_bieber__let_me_love_you/other.mp3"
        }
    },
    {
        "id": "drake__gods_plan",
        "title": "Gods Plan",
        "artist": "Drake",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/drake__gods_plan/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/drake__gods_plan/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/drake__gods_plan/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/drake__gods_plan/other.mp3"
        }
    },
    {
        "id": "drake_wizkid_kyla__one_dance",
        "title": "One Dance",
        "artist": "Drake, Wizkid, Kyla",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/drake_wizkid_kyla__one_dance/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/drake_wizkid_kyla__one_dance/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/drake_wizkid_kyla__one_dance/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/drake_wizkid_kyla__one_dance/other.mp3"
        }
    },
    {
        "id": "dua_lipa__dont_start_no",
        "title": "Don'T Start No",
        "artist": "Dua Lipa",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__dont_start_no/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__dont_start_no/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__dont_start_no/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__dont_start_no/other.mp3"
        }
    },
    {
        "id": "dua_lipa__levitating",
        "title": "Levitating",
        "artist": "Dua Lipa",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__levitating/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__levitating/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__levitating/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa__levitating/other.mp3"
        }
    },
    {
        "id": "dua_lipa_calvin_harris__one_kiss",
        "title": "One Kiss",
        "artist": "Dua Lipa, Calvin Harris",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa_calvin_harris__one_kiss/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa_calvin_harris__one_kiss/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa_calvin_harris__one_kiss/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/dua_lipa_calvin_harris__one_kiss/other.mp3"
        }
    },
    {
        "id": "ed_sheeran__perfect",
        "title": "Perfect",
        "artist": "Ed Sheeran",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__perfect/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__perfect/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__perfect/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__perfect/other.mp3"
        }
    },
    {
        "id": "ed_sheeran__photograph",
        "title": "Photograph",
        "artist": "Ed Sheeran",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__photograph/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__photograph/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__photograph/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__photograph/other.mp3"
        }
    },
    {
        "id": "ed_sheeran__shape_of_you",
        "title": "Shape Of You",
        "artist": "Ed Sheeran",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__shape_of_you/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__shape_of_you/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__shape_of_you/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__shape_of_you/other.mp3"
        }
    },
    {
        "id": "ed_sheeran__thinking_out_loud",
        "title": "Thinking Out Loud",
        "artist": "Ed Sheeran",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__thinking_out_loud/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__thinking_out_loud/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__thinking_out_loud/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/ed_sheeran__thinking_out_loud/other.mp3"
        }
    },
    {
        "id": "elton_john_dua_lipa__cold_heart",
        "title": "Cold Heart",
        "artist": "Elton John, Dua Lipa",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/elton_john_dua_lipa__cold_heart/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/elton_john_dua_lipa__cold_heart/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/elton_john_dua_lipa__cold_heart/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/elton_john_dua_lipa__cold_heart/other.mp3"
        }
    },
    {
        "id": "eminem__lose_yourself",
        "title": "Lose Yourself",
        "artist": "Eminem",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/eminem__lose_yourself/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/eminem__lose_yourself/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/eminem__lose_yourself/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/eminem__lose_yourself/other.mp3"
        }
    },
    {
        "id": "eminem__without_me",
        "title": "Without Me",
        "artist": "Eminem",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/eminem__without_me/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/eminem__without_me/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/eminem__without_me/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/eminem__without_me/other.mp3"
        }
    },
    {
        "id": "fleetwood_mac__dreams",
        "title": "Dreams",
        "artist": "Fleetwood Mac",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/fleetwood_mac__dreams/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/fleetwood_mac__dreams/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/fleetwood_mac__dreams/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/fleetwood_mac__dreams/other.mp3"
        }
    },
    {
        "id": "french_montana_swae_lee__unforgettable",
        "title": "Unforgettable",
        "artist": "French Montana, Swae Lee",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/french_montana_swae_lee__unforgettable/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/french_montana_swae_lee__unforgettable/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/french_montana_swae_lee__unforgettable/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/french_montana_swae_lee__unforgettable/other.mp3"
        }
    },
    {
        "id": "glass_animals__heat_waves",
        "title": "Heat Waves",
        "artist": "Glass Animals",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/glass_animals__heat_waves/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/glass_animals__heat_waves/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/glass_animals__heat_waves/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/glass_animals__heat_waves/other.mp3"
        }
    },
    {
        "id": "guns_n_roses__sweet_child_o_mine",
        "title": "Sweet Child O' Mine",
        "artist": "Guns N Roses",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/guns_n_roses__sweet_child_o_mine/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/guns_n_roses__sweet_child_o_mine/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/guns_n_roses__sweet_child_o_mine/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/guns_n_roses__sweet_child_o_mine/other.mp3"
        }
    },
    {
        "id": "harry_styles__as_it_was",
        "title": "As It Was",
        "artist": "Harry Styles",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__as_it_was/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__as_it_was/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__as_it_was/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__as_it_was/other.mp3"
        }
    },
    {
        "id": "harry_styles__watermelon_sugar",
        "title": "Watermelon Sugar",
        "artist": "Harry Styles",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__watermelon_sugar/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__watermelon_sugar/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__watermelon_sugar/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/harry_styles__watermelon_sugar/other.mp3"
        }
    },
    {
        "id": "hozier__take_me_to_churc",
        "title": "Take Me To Churc",
        "artist": "Hozier",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/hozier__take_me_to_churc/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/hozier__take_me_to_churc/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/hozier__take_me_to_churc/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/hozier__take_me_to_churc/other.mp3"
        }
    },
    {
        "id": "imagine_dragons__believer",
        "title": "Believer",
        "artist": "Imagine Dragons",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__believer/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__believer/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__believer/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__believer/other.mp3"
        }
    },
    {
        "id": "imagine_dragons__demons",
        "title": "Demons",
        "artist": "Imagine Dragons",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__demons/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__demons/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__demons/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__demons/other.mp3"
        }
    },
    {
        "id": "imagine_dragons__thunder",
        "title": "Thunder",
        "artist": "Imagine Dragons",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__thunder/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__thunder/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__thunder/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/imagine_dragons__thunder/other.mp3"
        }
    },
    {
        "id": "j_cole__no_role_modelz",
        "title": "No Role Modelz",
        "artist": "J Cole",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/j_cole__no_role_modelz/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/j_cole__no_role_modelz/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/j_cole__no_role_modelz/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/j_cole__no_role_modelz/other.mp3"
        }
    },
    {
        "id": "journey__dont_stop_believing",
        "title": "Dont Stop Believing",
        "artist": "Journey",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/journey__dont_stop_believing/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/journey__dont_stop_believing/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/journey__dont_stop_believing/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/journey__dont_stop_believing/other.mp3"
        }
    },
    {
        "id": "juice_wrld__lucid_dreams",
        "title": "Lucid Dreams",
        "artist": "Juice Wrld",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/juice_wrld__lucid_dreams/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/juice_wrld__lucid_dreams/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/juice_wrld__lucid_dreams/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/juice_wrld__lucid_dreams/other.mp3"
        }
    },
    {
        "id": "jung_kook__seven",
        "title": "Seven",
        "artist": "Jung Kook",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/jung_kook__seven/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/jung_kook__seven/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/jung_kook__seven/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/jung_kook__seven/other.mp3"
        }
    },
    {
        "id": "justin_bieber__love_yourself",
        "title": "Love Yourself",
        "artist": "Justin Bieber",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__love_yourself/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__love_yourself/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__love_yourself/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__love_yourself/other.mp3"
        }
    },
    {
        "id": "justin_bieber__sorry",
        "title": "Sorry",
        "artist": "Justin Bieber",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__sorry/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__sorry/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__sorry/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/justin_bieber__sorry/other.mp3"
        }
    },
    {
        "id": "kendrick_lamar__humble",
        "title": "Humble",
        "artist": "Kendrick Lamar",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/kendrick_lamar__humble/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/kendrick_lamar__humble/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/kendrick_lamar__humble/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/kendrick_lamar__humble/other.mp3"
        }
    },
    {
        "id": "lady_gaga_bradley_cooper__the_shallow",
        "title": "The Shallow",
        "artist": "Lady Gaga, Bradley Cooper",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/lady_gaga_bradley_cooper__the_shallow/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/lady_gaga_bradley_cooper__the_shallow/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/lady_gaga_bradley_cooper__the_shallow/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/lady_gaga_bradley_cooper__the_shallow/other.mp3"
        }
    },
    {
        "id": "linkin_park__in_the_end",
        "title": "In The End",
        "artist": "Linkin Park",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__in_the_end/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__in_the_end/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__in_the_end/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__in_the_end/other.mp3"
        }
    },
    {
        "id": "linkin_park__numb",
        "title": "Numb",
        "artist": "Linkin Park",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__numb/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__numb/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__numb/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/linkin_park__numb/other.mp3"
        }
    },
    {
        "id": "lord_huron__the_night_we_met",
        "title": "The Night We Met",
        "artist": "Lord Huron",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/lord_huron__the_night_we_met/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/lord_huron__the_night_we_met/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/lord_huron__the_night_we_met/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/lord_huron__the_night_we_met/other.mp3"
        }
    },
    {
        "id": "macklemore_ryan_lewis__cant_hold_us",
        "title": "Cant Hold Us",
        "artist": "Macklemore, Ryan Lewis",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/macklemore_ryan_lewis__cant_hold_us/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/macklemore_ryan_lewis__cant_hold_us/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/macklemore_ryan_lewis__cant_hold_us/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/macklemore_ryan_lewis__cant_hold_us/other.mp3"
        }
    },
    {
        "id": "major_lazer_dj_snake_mo__lean_on",
        "title": "Lean On",
        "artist": "Major Lazer, Dj Snake, Mo",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/major_lazer_dj_snake_mo__lean_on/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/major_lazer_dj_snake_mo__lean_on/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/major_lazer_dj_snake_mo__lean_on/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/major_lazer_dj_snake_mo__lean_on/other.mp3"
        }
    },
    {
        "id": "mariah_carey__all_i_want_for_christmas_is_you",
        "title": "All I Want For Christmas Is You",
        "artist": "Mariah Carey",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/mariah_carey__all_i_want_for_christmas_is_you/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/mariah_carey__all_i_want_for_christmas_is_you/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/mariah_carey__all_i_want_for_christmas_is_you/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/mariah_carey__all_i_want_for_christmas_is_you/other.mp3"
        }
    },
    {
        "id": "mark_ronson_bruno_mars__uptown_funk",
        "title": "Uptown Funk",
        "artist": "Mark Ronson, Bruno Mars",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/mark_ronson_bruno_mars__uptown_funk/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/mark_ronson_bruno_mars__uptown_funk/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/mark_ronson_bruno_mars__uptown_funk/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/mark_ronson_bruno_mars__uptown_funk/other.mp3"
        }
    },
    {
        "id": "maroon_5_wiz_khalifa_payphone",
        "title": "Maroon 5, Wiz Khalifa- Payphone",
        "artist": "Unknown",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/maroon_5_wiz_khalifa_payphone/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/maroon_5_wiz_khalifa_payphone/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/maroon_5_wiz_khalifa_payphone/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/maroon_5_wiz_khalifa_payphone/other.mp3"
        }
    },
    {
        "id": "marshmello_bastille__happier",
        "title": "Happier",
        "artist": "Marshmello, Bastille",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/marshmello_bastille__happier/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/marshmello_bastille__happier/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/marshmello_bastille__happier/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/marshmello_bastille__happier/other.mp3"
        }
    },
    {
        "id": "miley_cyrus__flowers",
        "title": "Flowers",
        "artist": "Miley Cyrus",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/miley_cyrus__flowers/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/miley_cyrus__flowers/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/miley_cyrus__flowers/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/miley_cyrus__flowers/other.mp3"
        }
    },
    {
        "id": "nirvana__smells_like_teen_spirit",
        "title": "Smells Like Teen Spirit",
        "artist": "Nirvana",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/nirvana__smells_like_teen_spirit/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/nirvana__smells_like_teen_spirit/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/nirvana__smells_like_teen_spirit/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/nirvana__smells_like_teen_spirit/other.mp3"
        }
    },
    {
        "id": "oasis__wonderwall",
        "title": "Wonderwall",
        "artist": "Oasis",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/oasis__wonderwall/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/oasis__wonderwall/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/oasis__wonderwall/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/oasis__wonderwall/other.mp3"
        }
    },
    {
        "id": "olivia_rodrigo__drivers_license",
        "title": "Drivers License",
        "artist": "Olivia Rodrigo",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__drivers_license/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__drivers_license/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__drivers_license/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__drivers_license/other.mp3"
        }
    },
    {
        "id": "olivia_rodrigo__good_4_u",
        "title": "Good 4 U",
        "artist": "Olivia Rodrigo",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__good_4_u/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__good_4_u/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__good_4_u/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/olivia_rodrigo__good_4_u/other.mp3"
        }
    },
    {
        "id": "one_republic__counting_stars",
        "title": "Counting Stars",
        "artist": "One Republic",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/one_republic__counting_stars/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/one_republic__counting_stars/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/one_republic__counting_stars/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/one_republic__counting_stars/other.mp3"
        }
    },
    {
        "id": "passenger__let_her_go",
        "title": "Let Her Go",
        "artist": "Passenger",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/passenger__let_her_go/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/passenger__let_her_go/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/passenger__let_her_go/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/passenger__let_her_go/other.mp3"
        }
    },
    {
        "id": "post_malone__circles",
        "title": "Circles",
        "artist": "Post Malone",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/post_malone__circles/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/post_malone__circles/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/post_malone__circles/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/post_malone__circles/other.mp3"
        }
    },
    {
        "id": "post_malone_21_savage__rockstar",
        "title": "Rockstar",
        "artist": "Post Malone, 21 Savage",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_21_savage__rockstar/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_21_savage__rockstar/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_21_savage__rockstar/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_21_savage__rockstar/other.mp3"
        }
    },
    {
        "id": "post_malone_swae_lee__sunflower",
        "title": "Sunflower",
        "artist": "Post Malone, Swae Lee",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_swae_lee__sunflower/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_swae_lee__sunflower/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_swae_lee__sunflower/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/post_malone_swae_lee__sunflower/other.mp3"
        }
    },
    {
        "id": "queen__bohemian_rhapsody",
        "title": "Bohemian Rhapsody",
        "artist": "Queen",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/queen__bohemian_rhapsody/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/queen__bohemian_rhapsody/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/queen__bohemian_rhapsody/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/queen__bohemian_rhapsody/other.mp3"
        }
    },
    {
        "id": "queen__dont_stop_me_now",
        "title": "Dont Stop Me Now",
        "artist": "Queen",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/queen__dont_stop_me_now/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/queen__dont_stop_me_now/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/queen__dont_stop_me_now/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/queen__dont_stop_me_now/other.mp3"
        }
    },
    {
        "id": "radiohead__creep",
        "title": "Creep",
        "artist": "Radiohead",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/radiohead__creep/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/radiohead__creep/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/radiohead__creep/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/radiohead__creep/other.mp3"
        }
    },
    {
        "id": "sabrina_carpenter__espresso",
        "title": "Espresso",
        "artist": "Sabrina Carpenter",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/sabrina_carpenter__espresso/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/sabrina_carpenter__espresso/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/sabrina_carpenter__espresso/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/sabrina_carpenter__espresso/other.mp3"
        }
    },
    {
        "id": "shawn_mendes__theres_nothing_holding_me_back",
        "title": "Theres Nothing Holding Me Back",
        "artist": "Shawn Mendes",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__theres_nothing_holding_me_back/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__theres_nothing_holding_me_back/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__theres_nothing_holding_me_back/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__theres_nothing_holding_me_back/other.mp3"
        }
    },
    {
        "id": "shawn_mendes__treat_you_better",
        "title": "Treat You Better",
        "artist": "Shawn Mendes",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__treat_you_better/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__treat_you_better/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__treat_you_better/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/shawn_mendes__treat_you_better/other.mp3"
        }
    },
    {
        "id": "sza__kill_bill",
        "title": "Kill Bill",
        "artist": "Sza",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/sza__kill_bill/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/sza__kill_bill/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/sza__kill_bill/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/sza__kill_bill/other.mp3"
        }
    },
    {
        "id": "sza_kendrick_lamar__all_the_stars",
        "title": "All The Stars",
        "artist": "Sza, Kendrick Lamar",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/sza_kendrick_lamar__all_the_stars/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/sza_kendrick_lamar__all_the_stars/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/sza_kendrick_lamar__all_the_stars/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/sza_kendrick_lamar__all_the_stars/other.mp3"
        }
    },
    {
        "id": "taylor_swift__cruel_summer",
        "title": "Cruel Summer",
        "artist": "Taylor Swift",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/taylor_swift__cruel_summer/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/taylor_swift__cruel_summer/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/taylor_swift__cruel_summer/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/taylor_swift__cruel_summer/other.mp3"
        }
    },
    {
        "id": "the_chainsmokers_halsey__closer",
        "title": "Closer",
        "artist": "The Chainsmokers, Halsey",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_chainsmokers_halsey__closer/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_chainsmokers_halsey__closer/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_chainsmokers_halsey__closer/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_chainsmokers_halsey__closer/other.mp3"
        }
    },
    {
        "id": "the_googoo_dolls__iris",
        "title": "Iris",
        "artist": "The Googoo Dolls",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_googoo_dolls__iris/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_googoo_dolls__iris/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_googoo_dolls__iris/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_googoo_dolls__iris/other.mp3"
        }
    },
    {
        "id": "the_kid_laroi_justin_bieber_stay",
        "title": "The Kid Laroi, Justin Bieber -Stay",
        "artist": "Unknown",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_kid_laroi_justin_bieber_stay/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_kid_laroi_justin_bieber_stay/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_kid_laroi_justin_bieber_stay/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_kid_laroi_justin_bieber_stay/other.mp3"
        }
    },
    {
        "id": "the_killers__mr_brightside",
        "title": "Mr Brightside",
        "artist": "The Killers",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_killers__mr_brightside/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_killers__mr_brightside/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_killers__mr_brightside/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_killers__mr_brightside/other.mp3"
        }
    },
    {
        "id": "the_neighbourhood__sweater_weather",
        "title": "Sweater Weather",
        "artist": "The Neighbourhood",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_neighbourhood__sweater_weather/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_neighbourhood__sweater_weather/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_neighbourhood__sweater_weather/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_neighbourhood__sweater_weather/other.mp3"
        }
    },
    {
        "id": "the_police__every_breath_you_take",
        "title": "Every Breath You Take",
        "artist": "The Police",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_police__every_breath_you_take/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_police__every_breath_you_take/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_police__every_breath_you_take/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_police__every_breath_you_take/other.mp3"
        }
    },
    {
        "id": "the_weeknd__blinding_lights",
        "title": "Blinding Lights",
        "artist": "The Weeknd",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__blinding_lights/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__blinding_lights/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__blinding_lights/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__blinding_lights/other.mp3"
        }
    },
    {
        "id": "the_weeknd__die_for_you",
        "title": "Die For You",
        "artist": "The Weeknd",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__die_for_you/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__die_for_you/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__die_for_you/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__die_for_you/other.mp3"
        }
    },
    {
        "id": "the_weeknd__save_your_tears",
        "title": "Save Your Tears",
        "artist": "The Weeknd",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__save_your_tears/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__save_your_tears/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__save_your_tears/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__save_your_tears/other.mp3"
        }
    },
    {
        "id": "the_weeknd__starboy",
        "title": "Starboy",
        "artist": "The Weeknd",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__starboy/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__starboy/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__starboy/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__starboy/other.mp3"
        }
    },
    {
        "id": "the_weeknd__the_hills",
        "title": "The Hills",
        "artist": "The Weeknd",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__the_hills/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__the_hills/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__the_hills/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/the_weeknd__the_hills/other.mp3"
        }
    },
    {
        "id": "tom_odell__another_love",
        "title": "Another Love",
        "artist": "Tom Odell",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/tom_odell__another_love/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/tom_odell__another_love/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/tom_odell__another_love/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/tom_odell__another_love/other.mp3"
        }
    },
    {
        "id": "tones__i__dance_monkey",
        "title": "Dance Monkey",
        "artist": "Tones & I",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/tones__i__dance_monkey/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/tones__i__dance_monkey/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/tones__i__dance_monkey/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/tones__i__dance_monkey/other.mp3"
        }
    },
    {
        "id": "travis_scott__goosebumps",
        "title": "Goosebumps",
        "artist": "Travis Scott",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__goosebumps/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__goosebumps/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__goosebumps/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__goosebumps/other.mp3"
        }
    },
    {
        "id": "travis_scott__sicko_mode",
        "title": "Sicko Mode",
        "artist": "Travis Scott",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__sicko_mode/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__sicko_mode/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__sicko_mode/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/travis_scott__sicko_mode/other.mp3"
        }
    },
    {
        "id": "tyler_the_creator_kali_uchis__see_you_again",
        "title": "See You Again",
        "artist": "Tyler The Creator, Kali Uchis",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/tyler_the_creator_kali_uchis__see_you_again/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/tyler_the_creator_kali_uchis__see_you_again/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/tyler_the_creator_kali_uchis__see_you_again/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/tyler_the_creator_kali_uchis__see_you_again/other.mp3"
        }
    },
    {
        "id": "vance_joy__riptide",
        "title": "Riptide",
        "artist": "Vance Joy",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/vance_joy__riptide/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/vance_joy__riptide/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/vance_joy__riptide/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/vance_joy__riptide/other.mp3"
        }
    },
    {
        "id": "xxxtentacion__sad",
        "title": "Sad",
        "artist": "Xxxtentacion",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/xxxtentacion__sad/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/xxxtentacion__sad/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/xxxtentacion__sad/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/xxxtentacion__sad/other.mp3"
        }
    }
]


async def seed():
    print("🌱 Initializing Database Connection...")
    await init_db()

    if not SONGS_DATA:
        print("❌ No songs in SONGS_DATA. Paste output from upload_to_azure.py first!")
        return

    inserted_count = 0
    skipped_count = 0

    for song_data in SONGS_DATA:
        # Check if song already exists (by title and artist)
        existing = await Song.find_one(
            Song.title == song_data["title"],
            Song.artist == song_data["artist"]
        )
        
        if existing:
            print(f"⚠️ '{song_data['title']}' by {song_data['artist']} already exists. Skipping.")
            skipped_count += 1
            continue

        # Create Stems Object
        stems_obj = Stems(**song_data["stems"])
        
        # Create Song Document
        new_song = Song(
            title=song_data["title"],
            artist=song_data["artist"],
            stems=stems_obj,
            lyrics_segment=song_data.get("lyrics_segment", ""),
            duration=song_data.get("duration", 10)
        )
        
        await new_song.insert()
        print(f"✅ Inserted '{song_data['title']}' by {song_data['artist']}")
        inserted_count += 1

    print(f"\n📊 Done! Inserted: {inserted_count}, Skipped: {skipped_count}")

if __name__ == "__main__":
    asyncio.run(seed())
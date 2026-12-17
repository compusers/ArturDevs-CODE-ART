import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from production_state import (new_project, plan, submit_menu, revise, audio_scope, authorize_audio,
                              reserve_audio, record_generation, record_verified_audio, visual_review,
                              review_matches, save_state, load_state)


class StateTests(unittest.TestCase):
    def setUp(self):
        self.state = new_project({"topic":"Demo","watermark":False},project_id="demo")
        self.audio_state=new_project({"topic":"Demo","preset":"social","narration":"male"})
        self.scope=audio_scope(track_id="voice-1",script="Hola",voice_id="esteban-id",language="es-MX")
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"state.json"

    def tearDown(self):
        self.temp.cleanup()

    def test_duplicate_modal_not_dispatched_after_resume(self):
        m=plan(self.state)
        self.assertTrue(m["dispatch_menu"])
        save_state(self.path,self.state)
        resumed=plan(load_state(self.path))
        self.assertFalse(resumed["dispatch_menu"])
        self.assertEqual(m["menu_id"],resumed["menu_id"])

    def test_submit_duplicate_response_idempotent(self):
        m=plan(self.state); a={"narration":"female","character_count":2}
        r=submit_menu(self.state,m["menu_id"],a)
        r2=submit_menu(self.state,m["menu_id"],a)
        self.assertEqual(r,r2)
        self.assertFalse(r2["dispatch_menu"])
        self.assertFalse(r2["values"]["watermark"])

    def test_submit_conflicting_replay(self):
        m=plan(self.state)
        submit_menu(self.state,m["menu_id"],{"narration":"female"})
        with self.assertRaises(ValueError):
            submit_menu(self.state,m["menu_id"],{"narration":"male"})

    def test_fixed_field_not_overwritten(self):
        m=plan(self.state)
        with self.assertRaises(ValueError):
            submit_menu(self.state,m["menu_id"],{"watermark":True})
        self.assertEqual(plan(self.state)["menu_id"],m["menu_id"])

    def test_missing_topic_keeps_prior_menu(self):
        s=new_project({})
        m=plan(s)
        with self.assertRaises(ValueError):
            submit_menu(s,m["menu_id"],{"narration":"female"})
        self.assertEqual(plan(s)["menu_id"],m["menu_id"])

    def test_stale_menu_rejected_after_revision(self):
        m=plan(self.state)
        r=revise(self.state,{"topic":"Nueva idea"})
        self.assertNotEqual(m["menu_id"],r["menu_id"])
        with self.assertRaises(ValueError):
            submit_menu(self.state,m["menu_id"],{})

    def test_no_audio_without_authorization(self):
        with self.assertRaises(ValueError):
            reserve_audio(self.audio_state,self.scope)

    def test_receipt_does_not_authorize_two_scopes(self):
        authorize_audio(self.audio_state,self.scope,"approval-1")
        other=audio_scope(track_id="voice-2",script="Hola",voice_id="esteban-id",language="es-MX")
        with self.assertRaises(ValueError):
            authorize_audio(self.audio_state,other,"approval-1")

    def test_reservation_crash_resume_does_not_call_twice(self):
        authorize_audio(self.audio_state,self.scope,"approval-1")
        self.assertTrue(reserve_audio(self.audio_state,self.scope)["call_provider"])
        save_state(self.path,self.audio_state)
        recovered=load_state(self.path)
        self.assertFalse(reserve_audio(recovered,self.scope)["call_provider"])
        self.assertEqual(recovered["audio"][self.scope]["status"],"reserved")

    def test_download_retry_reuses_generation(self):
        authorize_audio(self.audio_state,self.scope,"approval-1"); reserve_audio(self.audio_state,self.scope)
        record_generation(self.audio_state,self.scope,"provider-gen-1")
        r=reserve_audio(self.audio_state,self.scope)
        self.assertFalse(r["call_provider"])
        self.assertEqual(r["generation_id"],"provider-gen-1")
        record_verified_audio(self.audio_state,self.scope,"a"*64)
        self.assertEqual(reserve_audio(self.audio_state,self.scope)["status"],"verified")

    def test_generation_id_cannot_change(self):
        authorize_audio(self.audio_state,self.scope,"approval-1"); reserve_audio(self.audio_state,self.scope)
        record_generation(self.audio_state,self.scope,"provider-gen-1")
        with self.assertRaises(ValueError):
            record_generation(self.audio_state,self.scope,"provider-gen-2")

    def test_verified_audio_cannot_silently_change(self):
        authorize_audio(self.audio_state,self.scope,"approval-1"); reserve_audio(self.audio_state,self.scope)
        record_generation(self.audio_state,self.scope,"gen")
        record_verified_audio(self.audio_state,self.scope,"a"*64)
        with self.assertRaises(ValueError):
            record_verified_audio(self.audio_state,self.scope,"b"*64)

    def test_audio_scope_script_voice_language_specific(self):
        for patch in ({"script":"Adiós"},{"voice_id":"other"},{"language":"en-US"}):
            params={"track_id":"voice-1","script":"Hola","voice_id":"esteban-id","language":"es-MX",**patch}
            self.assertNotEqual(audio_scope(**params),self.scope)

    def test_supervision_requires_human_visual_review(self):
        s=new_project({"topic":"Demo","preset":"social","mode":"review"})
        p=plan(s)
        with self.assertRaises(ValueError):
            visual_review(s,configuration_sha256=p["configuration_sha256"],assets_sha256="a"*64,kind="internal",evidence_id="review")
        visual_review(s,configuration_sha256=p["configuration_sha256"],assets_sha256="a"*64,kind="user",evidence_id="review")
        self.assertTrue(review_matches(s,p["configuration_sha256"],"a"*64))

    def test_visual_change_invalidates_review_not_audio(self):
        s=new_project({"topic":"Demo","preset":"social"})
        p=plan(s); authorize_audio(s,self.scope,"authorization")
        visual_review(s,configuration_sha256=p["configuration_sha256"],assets_sha256="a"*64,kind="internal",evidence_id="review")
        self.assertFalse(review_matches(s,p["configuration_sha256"],"b"*64))
        revise(s,{"watermark":False})
        self.assertFalse(review_matches(s,p["configuration_sha256"],"a"*64))
        self.assertIn(self.scope,s["audio"])

    def test_corrupt_ledger_fails_closed(self):
        authorize_audio(self.audio_state,self.scope,"approval-1")
        self.audio_state["audio"][self.scope]["status"]="invented"
        save_state(self.path,self.audio_state)
        with self.assertRaises(ValueError):
            load_state(self.path)

    def test_silent_or_unconfigured_cannot_authorize_external_audio(self):
        for s in (self.state,new_project({"topic":"Logo","preset":"identity"})):
            with self.assertRaises(ValueError):
                authorize_audio(s,self.scope,"receipt")

    def test_disable_narration_blocks_reserved_generation(self):
        authorize_audio(self.audio_state,self.scope,"receipt")
        revise(self.audio_state,{"narration":"none"})
        with self.assertRaises(ValueError):
            reserve_audio(self.audio_state,self.scope)

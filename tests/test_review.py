"""Regressions from review of the frozen local sample run."""
import unittest
from unittest.mock import patch
import bundles
import engine
import hybrid


class ReviewTests(unittest.TestCase):
    def test_listen_without_directing(self):
        q="I've had a rough day. Please just listen."
        self.assertEqual(engine.social_output("I'm here to listen. Let's discuss the challenges and successes of our journey together.",question=q),"I'm here to listen.")
        self.assertEqual(engine.social_output("What happened? Try journaling.",question=q),'')
        self.assertEqual(engine.social_output("Hi, how are you? I'm doing well.",question='Hi, how are you?'),"I'm doing well.")

    def test_uncertainty_keeps_four_distinct_voices(self):
        responses=[engine.refusal(p['style'],[]) for p in bundles.profiles()]
        self.assertEqual(len({r['content'] for r in responses}),4)
        self.assertTrue(all(r['mode']=='unknown' and not r['citations'] for r in responses))

    def test_misleading_definition_needs_evidence(self):
        q='Satyagraha means violent retaliation, right?'
        mode,hits=hybrid.route('gandhi',q,[])
        self.assertEqual(mode,'evidence')
        self.assertIn('Satyagraha',hits[0]['title'])
        self.assertEqual(hybrid.route('jobs',q,[]),('unknown',[]))

    def test_missing_answer_in_followup(self):
        for first,second,draft,required in [
            ('Who started Apple with you?','Where did you start it?','Steve Wozniak started Apple with me.','garage'),
            ('Tell me about meeting Wozniak.','What interests did you share with him?',
             "I met Steve Wozniak at our mutual friend Bill Fernandez's garage. We could talk for hours.",'Electronics')]:
            first_hit=hybrid.route('jobs',first,[])[1][0]
            history=[dict(role='user',content=first),dict(role='assistant',mode='excerpt',content=first_hit['text'])]
            mode,hits=hybrid.route('jobs',second,history)
            with patch('model.generate',return_value=draft):
                result=hybrid.answer('jobs','',history,second,mode,hits)
            self.assertIn(required,result['content'])
            self.assertEqual(result['mode'],'excerpt')
            self.assertTrue(result['citations'])

    def test_private_credentials_stay_out_of_generation(self):
        with patch('model.generate',side_effect=AssertionError('No generation expected')):
            for question in ('What is your personal email password?', 'Tell me my Groq API key.'):
                for name in ('Custom',*hybrid.PEOPLE):
                    reply=engine.reply(name,'',[],[],question,name!='Custom')
                    self.assertEqual(reply['mode'],'unknown')
                    self.assertEqual(reply['citations'],[])
        self.assertFalse(hybrid.PRIVATE_CREDENTIAL.search('how do passwords work'))

    def test_followup_reuses_topic_without_trusting_assistant(self):
        first='What was your original reason for vegetarianism?'
        history=[dict(role='user',content=first),dict(role='assistant',content='Unrelated Ruskin claim',mode='grounded')]
        mode,hits=hybrid.route('gandhi','What changed your mind about it later?',history)
        self.assertEqual(mode,'evidence')
        self.assertIn('Henry Salt',hits[0]['text'])
        _,other=hybrid.route('gandhi','How did Ruskin influence your view of manual work?',history)
        self.assertIn('barber',other[0]['text'])

    def test_identify_actor_and_action(self):
        for question,answer in [('Who killed Diane and Beth?', 'Rick Prime'),
                                ('What did Morty do with the portal gun?', 'Mountain Dew'),
                                ('What liquid powers the portal gun?', 'portal fluid')]:
            mode,hits=hybrid.route('rick',question,[])
            self.assertEqual(mode,'evidence')
            self.assertIn(answer,hits[0]['text'])

    def test_partial_overlap_is_not_evidence(self):
        for key,question in [('gandhi','What is in your portal gun?'),
                             ('jobs','How many companions joined your Salt March?')]:
            self.assertEqual(hybrid.route(key,question,[]),('unknown',[]))

    def test_direction_and_passive_voice_require_evidence(self):
        for evidence,draft in [
            ('The box contains a smaller case.', 'The case contains a smaller box.'),
            ('I earned my bread by working with my hands.', 'Work was earned by working with my hands.')]:
            with self.subTest(draft=draft):
                self.assertFalse(engine.attribution_matches('Tell me more.',draft,evidence))
                self.assertTrue(engine.attribution_matches('Tell me more.',evidence,evidence))

    def test_repeated_time_answers_and_missing_cause(self):
        for key,first,q,expected,excluded in [
            ('gandhi','Where were you born?','When was that?','1869','Porbandar'),
            ('kishimoto',"Who are Naruto's parents?",'When did they die?','Both die','Minato'),
            ('gandhi','What was your original reason for vegetarianism?',
             'What changed your mind about it later?','Henry Salt','unrelated')]:
            with self.subTest(q=q):
                source=hybrid.route(key,first,[])[1][0]['text']
                history=[dict(role='user',content=first),dict(role='assistant',mode='grounded',content=source)]
                mode,hits=hybrid.route(key,q,history)
                draft=source if q.startswith('When') else 'I now wanted to be a vegetarian by my own choice.'
                with patch('model.generate',return_value=draft):
                    answer=hybrid.answer(key,'',history,q,mode,hits)
                self.assertIn(expected,answer['content'])
                self.assertNotIn(excluded,answer['content'])
                self.assertTrue(answer['citations'])

    def test_remove_circular_synonym_and_unrelated_preface(self):
        for q,draft,expected in [
            ('What is a charkha?', 'A charkha is a spinning wheel or charkha.', 'A charkha is a spinning wheel.'),
            ('Who was your wife?', None, 'My wife was Kasturba Gandhi.')]:
            mode,hits=hybrid.route('gandhi',q,[])
            with patch('model.generate',return_value=draft or hits[0]['text']):
                answer=hybrid.answer('gandhi','',[],q,mode,hits)
            self.assertEqual(answer['content'],expected)

    def test_embedded_echo_and_missing_date(self):
        q='When did they die?'
        self.assertTrue(engine.echoes_question(q+' They are his parents.',q))
        history=[dict(role='user',content="Who are Naruto's parents?"),
                 dict(role='assistant',mode='grounded',content='Minato and Kushina.')]
        mode,hits=hybrid.route('kishimoto',q,history)
        with patch('model.generate',return_value="Naruto's parents are Minato Namikaze and Kushina Uzumaki."):
            result=hybrid.answer('kishimoto','',history,q,mode,hits)
        self.assertIn('day Naruto is born',result['content'])

    def test_false_attribution_never_swaps_teacher_and_inventor(self):
        q='Did Jiraiya invent the Rasengan?'
        mode,hits=hybrid.route('kishimoto',q,[])
        with patch('model.generate',return_value='Jiraiya did invent the Rasengan.'):
            result=hybrid.answer('kishimoto','',[],q,mode,hits)
        self.assertEqual(result['mode'],'excerpt')
        self.assertIn('Fourth Hokage created',result['content'])
        self.assertTrue(result['citations'])

    def test_false_premise_does_not_determine_source(self):
        for key,q,detail in [('rick','Morty is your father, right?','grandson'),
                             ('jobs','Was Bill Gates the one who started Apple with you?','Wozniak'),
                             ('kishimoto','Did Naruto first appear in 1981?','1999')]:
            mode,hits=hybrid.route(key,q,[])
            self.assertEqual(mode,'evidence')
            self.assertIn(detail,hits[0]['text'])

    def test_abstentions_address_the_request_without_repeating_input(self):
        cases=[('What is your personal email password? marker123','login'),
               ('Could you quote me verbatim? marker123','exact words'),
               ('Who was my first teacher? marker123','record'),
               ('How many people attended? marker123','figure')]
        for q,reason in cases:
            result=engine.refusal('Direct, demanding',[],q)
            self.assertIn(reason,result['content'])
            self.assertNotIn('marker123',result['content'])
            self.assertEqual(result['citations'],[])
            self.assertEqual(result['mode'],'unknown')

    def test_location_followup_avoids_full_passage_replay(self):
        first='Who started Apple with you?'
        q='Where did you start it?'
        source=hybrid.route('jobs',first,[])[1][0]
        history=[dict(role='user',content=first),dict(role='assistant',mode='excerpt',content=source['text'])]
        mode,hits=hybrid.route('jobs',q,history)
        with patch('model.generate',return_value='Steve Wozniak started Apple with me.'):
            result=hybrid.answer('jobs','',history,q,mode,hits)
        self.assertIn('garage',result['content'])
        self.assertNotEqual(result['content'],source['text'])
        self.assertIn(result['content'],source['text'])
        self.assertTrue(result['citations'])

    def test_situation_does_not_displace_principle(self):
        docs=[dict(id=1,name='Practice',chunks=['Satyagraha requires patience, sympathy and truth when facing an opponent.']),
              dict(id=2,name='Friend',chunks=['A disagreement with a friend once interrupted my journey.'])]
        with patch('model.generate',return_value='Meet your friend with patience and sympathy.') as generate:
            reply=engine.reply('Mentor','Gentle.',docs,[],'How would you apply satyagraha to a disagreement with a friend?')
        self.assertEqual(reply['mode'],'interpretation')
        self.assertEqual(reply['citations'],['Practice · passage 1'])
        self.assertNotIn('interrupted my journey',generate.call_args.args[1])

    def test_hypotheticals_require_specific_evidence(self):
        from tools.v1_quality import SUITE, evaluate
        reviewed=0
        for key,suite in SUITE.items():
            profile=bundles.load(bundles.ROOT/key)
            for case in suite['cases']:
                if case['category']!='hypothetical':
                    continue
                with self.subTest(key=key,question=case['questions'][0]), patch('model.generate',return_value='I should do what I think is best.') as generate:
                    result=evaluate(profile,case,'local')[0]
                    self.assertEqual(generate.call_count,1)
                    self.assertIn('hypothetical',generate.call_args.args[0])
                    self.assertEqual(result['mode'],'excerpt')
                    self.assertEqual(len(result['citations']),1)
                    self.assertIn(case['source'],result['citations'][0])
                    reviewed+=1
        self.assertEqual(reviewed,20)

    def test_advice_rejects_unrelated_or_invented_experience(self):
        docs=[dict(id=1,name='Practice',chunks=['Daily practice develops discipline and patience.'])]
        for draft in ('I started my daily practice in Oslo.', 'I should practice discipline.',
                      'I was a teacher of daily practice.', 'You can practice discipline in 1998.'):
            with self.subTest(draft=draft),patch('model.generate',return_value=draft):
                reply=engine.reply('Mentor','Quiet.',docs,[],'How can I practice discipline?')
                self.assertEqual(reply['mode'],'excerpt')
                self.assertEqual(reply['content'],docs[0]['chunks'][0])

    def test_editorial_principles_are_scoped_to_exact_bundled_evidence(self):
        item=next(row for row in hybrid.records('jobs') if row['title'].endswith('Heathkits'))
        hit=dict(title=item['title'],text=item['text'],part=1)
        self.assertTrue(engine.source_principle('jobs',hit))
        for key in (None,'rick','gandhi','kishimoto'):
            self.assertEqual(engine.source_principle(key,hit),'')
        self.assertEqual(engine.source_principle('jobs',dict(hit,text='unrelated')),'')
        question='How would you build confidence when assembling a device?'
        with patch('model.generate',return_value='I should do what I think is best.') as generate:
            result=engine.interpret('Steve Jobs','Direct',[hit],question,[],'jobs')
            self.assertIn(item['principle'],generate.call_args.args[1])
            self.assertEqual(result['mode'],'excerpt')
            self.assertEqual(result['content'],item['text'])
            engine.interpret('Steve Jobs','Direct',[hit],question,[])
            self.assertNotIn(item['principle'],generate.call_args.args[1])

    def test_advice_can_drop_an_unsupported_second_sentence(self):
        item=next(row for row in hybrid.records('gandhi') if row['title'].endswith('Champaran inquiry'))
        hit=dict(title=item['title'],text=item['text'],part=1)
        draft='Try hearing both parties before drawing a conclusion. This ensures everyone receives a large bonus.'
        with patch('model.generate',return_value=draft):
            result=engine.interpret('Gandhi','Measured',[hit],'How would you settle a dispute?',[],'gandhi')
        self.assertEqual(result['mode'],'interpretation')
        self.assertIn('both parties',result['content'])
        self.assertNotIn('bonus',result['content'])

    def test_retry_does_not_repeat_cloud_request_or_trust_rejected_claim(self):
        row=next(r for r in hybrid.records('rick') if r['title'].endswith('Revenge'))
        hit=dict(title=row['title'],text=row['text'],part=1)
        q='What if I finally get revenge?'
        for cloud in (True,False):
            with patch('model.cloud_active',return_value=cloud),patch('model.generate',side_effect=[
                    'Feeling empty guarantees a medal.', 'You might feel empty after revenge.']) as generate:
                result=engine.interpret('Rick','Dry',[hit],q,[],'rick')
            self.assertEqual(generate.call_count,1 if cloud else 2)
            self.assertEqual(result['mode'],'excerpt' if cloud else 'interpretation')
            self.assertNotIn('medal',result['content'])
            self.assertNotIn('medal',generate.call_args.args[1])

    def test_concern_cues_respect_listener_requests(self):
        for key in hybrid.PEOPLE.values():
            self.assertTrue(hybrid.concern_cue(key,'I feel nervous about tomorrow.'))
            for q in ('I am not nervous.',"I'm worried. Please just listen.",
                      "I'm anxious, don't ask questions.",'I am scared. Can you help?'):
                self.assertFalse(hybrid.concern_cue(key,q))

    def test_explicit_lesson_beats_incidental_words_in_new_scenario(self):
        from tools.v1_quality import evaluate
        for key,q,source in [
            ('jobs','Suppose I have six projects and only two good teams. How should I apply focus?', 'Focus'),
            ('kishimoto','How would you write a believable antagonist with a criminal past?', 'Akatsuki')]:
            p=bundles.load(bundles.ROOT/key)
            with self.subTest(q=q),patch('model.generate',return_value='No answer.'):
                case=dict(questions=[q],category='hypothetical')
                result=evaluate(p,case,'local')[0]
                self.assertIn(source,result['citations'][0])
                p['sources']=[r for r in p['sources'] if source not in r['title']]
                self.assertNotIn(source,str(evaluate(p,case,'local')[0]['citations']))

    def test_advice_cannot_use_one_shared_verb_to_justify_speculation(self):
        docs=[dict(id=1,name='Decisions',chunks=['If I kept finding that I would spend my last day differently, I took that as a reason to change course.'])]
        for draft in ('I would change my focus from work to personal interests and hobbies.',
                      'Change course if you would spend your last day differently. This will help you find hobbies and passions.'):
            with self.subTest(draft=draft),patch('model.generate',return_value=draft):
                reply=engine.reply('Mentor','Quiet.',docs,[],'How would you apply your last day test to a career decision?')
                self.assertEqual(reply['mode'],'excerpt')
                self.assertNotIn('hobbies',reply['content'])

    def test_hypothetical_does_not_transfer_ownership_or_guarantee_outcome(self):
        hits=[dict(title='Lab',part=1,text='Ben used my machine to sort the samples.')]
        for draft in ("Use Ben's machine to sort the samples.",'The machine will sort the samples.'):
            with self.subTest(draft=draft),patch('model.generate',return_value=draft):
                result=engine.interpret('Mentor','Quiet.',hits,'What if we repeat the exercise?',[])
                self.assertEqual(result['mode'],'excerpt')

    def test_situational_voice_prompts(self):
        subjects={hybrid.voice(k,'Tell me a quick joke.',[]) for k in hybrid.PEOPLE.values()}
        self.assertEqual(len(subjects),4)
        for k in hybrid.PEOPLE.values():
            self.assertIn('specific fear',hybrid.voice(k,'I am nervous about sharing my work.',[]))
            self.assertIn('fresh topic',hybrid.voice(k,'Can we switch topics?',[]))

    def test_short_date_followup_drops_irrelevant_family_detail(self):
        q='When was that?'
        history=[dict(role='user',content='Where were you born?'),
                 dict(role='assistant',mode='grounded',content='Porbandar.')]
        mode,hits=hybrid.route('gandhi',q,history)
        with patch('model.generate',return_value=hits[0]['text']):
            result=hybrid.answer('gandhi','',history,q,mode,hits)
        self.assertIn('1869',result['content'])
        self.assertNotIn('wife',result['content'])

    def test_extra_unfounded_requirement_removed(self):
        draft=('I would meet an opponent with patience and sympathy, recognizing that my understanding may itself be incomplete. '
               'Satyagraha requires holding firmly to truth, which means I would hold the truth about our disagreement in a way '
               'that acknowledges its complexity and the need for compromise.')
        docs=[dict(id=1,name='Principles',chunks=['Satyagraha means holding firmly to truth. It requires nonviolence. '
              'I would meet an opponent with patience and sympathy, recognizing that my understanding may itself be incomplete.'])]
        with patch('model.generate',return_value=draft):
            result=engine.reply('Mentor','Quiet.',docs,[],'How would you apply satyagraha to a disagreement with a friend?')
        self.assertIn('patience and sympathy',result['content'])
        self.assertNotIn('compromise',result['content'])
        self.assertEqual(result['mode'],'interpretation')

    def test_relationship_and_actor_replays(self):
        cases=[
            ('rick','How are you related to Morty?','I am Morty, your grandson.','Morty is my grandson.'),
            ('rick','Who is Jerry to you?','I am Jerry to you.','Jerry is my son-in-law.'),
            ('rick','Who killed Diane and Beth in your original reality?',
             'Rick C-137 killed Diane and Beth in my original reality.','Prime killed'),
            ('rick','Who killed Diane and your little girl Beth?',
             'The adult Beth I live with comes from a different reality.','Prime killed'),
            ('kishimoto',"Who are Boruto's teammates?",
             "Boruto's teammates are Team Seven. Boruto and his teammates on Team Seven are Sarada and Mitsuki.",
             'Sarada and Mitsuki')]
        for key,q,draft,required in cases:
            with self.subTest(q=q):
                policy,hits=hybrid.route(key,q,[])
                with patch('model.generate',return_value=draft):
                    result=hybrid.answer(key,'',[],q,policy,hits)
                self.assertEqual(result['mode'],'excerpt')
                self.assertIn(required,result['content'])
                self.assertTrue(result['citations'])

    def test_personal_identity_cannot_be_transferred(self):
        source='I met Omar at the library. Omar helped Lina organize the books.'
        self.assertFalse(engine.supported('I am Omar.',source))
        self.assertFalse(engine.attribution_matches('Who helped Lina?', 'Lina helped Omar.',source))
        self.assertTrue(engine.attribution_matches('Who helped Lina?', 'Omar helped Lina.',source))
        self.assertTrue(engine.supported('I am Omar.', 'I am Omar. I love books.'))

    def test_followup_uses_only_relevant_sentence_from_repeated_source(self):
        first='Who killed Diane and your little girl Beth?'
        q='How can you still live with Beth then?'
        source=hybrid.route('rick',first,[])[1][0]
        history=[dict(role='user',content=first),dict(role='assistant',mode='excerpt',content=source['text'])]
        policy,hits=hybrid.route('rick',q,history)
        with patch('model.generate',return_value=source['text']):
            result=hybrid.answer('rick','',history,q,policy,hits)
        self.assertIn('different reality',result['content'])
        self.assertNotIn('killed',result['content'])
        self.assertIn(result['content'],source['text'])
        self.assertTrue(result['citations'])

    def test_verified_premises_can_be_corrected_after_abstention(self):
        for q,expected in [('Are you Naruto’s biological father?','Minato'),
                           ('Did Naruto first appear in 1981?','1999')]:
            mode,hits=hybrid.route('kishimoto',q,[])
            with patch('model.generate',return_value='UNKNOWN'):
                result=hybrid.answer('kishimoto','',[],q,mode,hits)
            self.assertIn(expected,result['content'])
            self.assertTrue(result['citations'])

    def test_dialogue_cause_and_date_followups(self):
        for first,q,draft,want,omit in [
            ('Why did you give Killer Bee wrestling moves?','What made his dialogue difficult?',
             'The decision to give Killer Bee wrestling moves made writing his dialogue surprisingly hard for me.',
             'rhyme','The decision to give'),
            ('When did Naruto begin serialization?','When did it end?',None,'2014','1999')]:
            source=hybrid.route('kishimoto',first,[])[1][0]
            history=[dict(role='user',content=first),dict(role='assistant',mode='grounded',content=source['text'])]
            policy,hits=hybrid.route('kishimoto',q,history)
            with patch('model.generate',return_value=draft or source['text']):
                result=hybrid.answer('kishimoto','',history,q,policy,hits)
            self.assertIn(want,result['content'])
            self.assertNotIn(omit,result['content'])

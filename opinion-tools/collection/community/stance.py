# 여론조사와 견줄 안건 12개의 찬성·반대 표현. 양쪽 검색어 수가 같다. 이렇게 받은 글로 찬성률을 계산하면 안 된다(검색어가 비율을 정함)
ST={
'drugs':(['"legalize marijuana"','"legalize weed"','"legalize cannabis"'],['"against legalization" marijuana','"ban marijuana"','"keep weed illegal"']),
'ai_rules':(['"regulate AI"','"AI needs regulation"','"ban AI"'],['"overregulate AI"','"stop regulating AI"','"AI regulation" stifle innovation']),
'healthcare':(['"healthcare is a human right"','"we need universal healthcare"','"medicare for all now"'],['"socialized medicine"','"government-run healthcare"','"against universal healthcare"']),
'unions':(['"join a union"','"support unions"','"unions work"'],['"anti-union"','"unions are bad"','"right to work" state good']),
'nuclear':(['"build nuclear"','"we need nuclear"','"pro-nuclear"'],['"no nuclear"','"anti-nuclear"','"nuclear is too expensive"']),
'school_choice':(['"support school choice"','"education freedom"','"fund students not systems"'],['"stop vouchers"','"voucher scam"','"defund public schools"']),
'guns':(['"ban assault weapons"','"we need gun control"','"gun control now"'],['"shall not be infringed"','"gun control doesn\'t work"','"gun rights"']),
'death_penalty':(['"support the death penalty"','"bring back the death penalty"','"deserves the death penalty"'],['"abolish the death penalty"','"against the death penalty"','"death penalty is wrong"']),
'ukraine':(['"aid to Ukraine"','"arm Ukraine"','"stand with Ukraine"'],['"stop funding Ukraine"','"no more money for Ukraine"','"not our war" Ukraine']),
'gaza':(['"support Israel"','"stand with Israel"','"Israel has a right to defend"'],['"stop arming Israel"','"arms embargo" Israel','"no weapons to Israel"']),
'tariffs':(['"tariffs work"','"support tariffs"','"tariffs are good"'],['"tariffs are a tax"','"end the tariffs"','"tariffs are bad"']),
'gambling':(['"legalize sports betting"','"legal sports betting"','"let people gamble"'],['"ban sports betting"','"ban gambling ads"','"sports betting is ruining"']),
}
SIDE={q:(k,s) for k,(a,b) in ST.items() for s,L in(('찬성 쪽',a),('반대 쪽',b)) for q in L}

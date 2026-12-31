import re
T={
'온라인 수업':r"online (?:class|school|learning|course|instruction|education)\w*|distance (?:learning|education)|remote (?:learning|school|teaching|instruction)\w*|virtual (?:school|learning|class|instruction)\w*|cyber ?school\w*|zoom class\w*|e-learning",
'방과후 활동 의무':r"extra-?curricular\w*|after-?school (?:activit|program|club)\w*|school clubs?",
'봉사활동 의무':r"(?:mandatory|required?|requiring|compulsory|forced) (?:\w+ ){0,3}(?:community service|volunteer\w*)|(?:community service|volunteer(?:ing)?|service learning)[- ](?:hours?|requirement|graduation)\w*|(?:community service|volunteer\w*)[^.]{0,60}(?:graduat|high school|student)\w*",
'운전 중 휴대폰':r"(?:text\w*|phones?|cell ?phones?)[^.]{0,30}(?:while|when|and) driving|distracted driv\w+|(?:driving|driver)\w*[^.]{0,30}(?:texting|cell ?phone|on (?:the|their|his|her) phone)",
'자율주행차':r"(?:driver-?less|self-?driving|autonomous) (?:car|vehicle|truck|bus)\w*",
'금서':r"book ban\w*|bann?(?:ed|ing) (?:\w+ )?books?|censor\w*[^.]{0,30}(?:books?|librar)\w*|school librar\w+|(?:remov|pull|challeng)\w+ (?:\w+ ){0,3}books?|age[- ]appropriate books?|inappropriate books?",
'청소년 연애':r"(?:teen\w*|daughter|son|1[1-7][- ]year[- ]old|high school)[^.]{0,60}(?:dating|girlfriend|boyfriend)|(?:dating|girlfriend|boyfriend)[^.]{0,60}(?:teen\w*|daughter|my son|high school|years? old)",
'인터넷 중독':r"(?:internet|phone|screen|game|gaming|video ?games?|social media|device|ipad|tablet)[- ]addict\w*|addict\w*[^.]{0,30}(?:internet|phone|screens?|video ?games?|gaming|social media|devices?|ipad|tablet)|screen[- ]?time",
'커닝·표절':r"plagiari\w+|cheat(?:ing|ed|er)?s?\b[^.]{0,40}(?:exam|test|student|class|homework|assignment)\w*|(?:exam|test|student|homework|assignment)\w*[^.]{0,40}\bcheat\w*",
'학교 휴대폰':r"(?:cell|mobile|smart)?-? ?phones?[^.]{0,40}(?:in|at|during|from) (?:the )?(?:school|class|classroom|lecture)\w*|(?:school|class|classroom|teacher|lecture)\w*[^.]{0,40}(?:cell|mobile|smart) ?-?phones?",
'등교 시간':r"(?:school|class\w*) (?:start|begin)\w*[^.]{0,20}(?:time|early|later|a\.?m)|start times?[^.]{0,30}school|later start",
'인공지능':r"chat ?gpt|\bAI\b|artificial intelligence|\bLLMs?\b",
'숙제':r"\bhomework",'유급·진급':r"(?:hold|held|holding) (?:\w+ )?back|repeat\w* (?:a |the )?(?:grade|year)|social promotion|skip\w* (?:a )?grade",
'청소년 아르바이트':r"(?:teen\w*|high school\w*|student)[^.]{0,40}(?:part-?time job|summer job|after-?school job)",
'대중교통·차 없는 도시':r"car-?free|public transit|public transport\w*|bike lanes?|light rail",
}
T={k:re.compile(r'\b(?:'+v+')',re.I if k!='인공지능' else 0) for k,v in T.items()}

# 번역 도구

번역 루틴과 사람이 같이 쓰는 기준과 검사 스크립트예요.

- `languages.json`: 사이트 전체의 기준 언어 목록이에요. 직접 번역하는 언어(en·es·fr·de·ja), 영어로 대신 보여 주는 언어, 영어를 다른 글자로 그리는 표기(au·sg·em), 뺀 언어(zh)를 나눠 적었어요. 새 게임이나 새 i18n 표는 이 목록을 따라요.
- `wiki_commits.py`: 허브 main에서 위키를 바꾼 커밋과 바뀐 문서 키를 뽑아요. 기본은 마지막 번역 커밋(wiki/tr을 바꾼 커밋) 뒤부터예요. 번역 루틴을 돌리기 전에 먼저 실행하면 "변경 없음"을 기록으로 말할 수 있어요.
- `tr_check.py`: 위키 번역(`wiki`)이나 패치노트 파일(`notes <파일>...`)을 검사해요. 빠진 번역, 낡은 번역, 줄 구조, 남은 한글, 원문보다 훨씬 긴 줄을 CHECK로, 숫자 표기 차이와 긴 제목을 참고로 보여 줘요.

```
git fetch origin
python3 i18n/wiki_commits.py
python3 i18n/tr_check.py wiki
python3 i18n/tr_check.py notes ../games/patchnotes.json ../games/*/patchnotes.json
```

#!/bin/bash
# Tests for version 3 in the N95's own Python (2.2) on a pretend phone. No real phone, no real texts. About 30 seconds.
# The test image: docker build -t n95py22:1 test/py22
cd "$(dirname "$0")/.."; T=$(mktemp -d); chmod 755 $T; trap 'rm -rf $T' EXIT; F=0
printf '[NAS] 192.168.1.10, 445\n[Plex] 192.168.1.11, 32400\n[Router] 192.168.1.1, 80\n' > $T/four.txt
printf '[NAS] 192.168.1.10:445\n' > $T/one.txt
printf '\xef\xbb\xbf# mine\r\n[B\xc3\xb8rge, box] 192.168.1.20\r\nCaf\xc3\xa9, 80\r\nbad line\r\nNo port,\r\nX, 99999\r\n[Bad] 1.2.3\r\nLost, 81\r\n[Empty] 192.168.1.30\r\nreport = 192.168.1.5:4045\r\n[Two] 192.168.1.21:22\r\n' > $T/odd.txt
{ echo '[Big] 192.168.1.40'; for i in $(seq 60); do echo "Service $i, $((1000+i))"; done; } > $T/many.txt
printf '[Med] 192.168.1.10\nJellyfin, 8096\nSonarr, 8989\nreport = 192.168.1.5:4045\n' > $T/rep.txt; echo hello > $T/junk.txt
printf '[NAS] 192.168.1.10, 445\n[VPS] 203.0.113.5\nSite, 443\nMail, 25\n[Cloud] 203.0.113.6, 443\n' > $T/away.txt
P=""; O="owner:07700900123"; B="list:/w/examples/n95watch.txt"
phone(){ n=$1; shift; timeout 50 docker run --rm --network none --memory 200m -v "$PWD:/w:ro" -v $T:/t:ro n95py22:1 /py/python /w/test/fake_phone.py /w/phone/default.py "$@" >$T/o_$n 2>&1 & P="$P $!"; }
F1=""; for i in $(seq 1 2 25); do F1="$F1 down:192.168.1.1:80:$i-$((i+1))"; done; phone flap 27 $O list:/t/four.txt $F1; SLOW=$!; P=""
phone ok 4 $O $B; phone one 5 $O $B down:192.168.1.10:8096:1-3; phone refused 5 $O $B stop:192.168.1.10:8096:1-3; phone server 6 $O $B down:192.168.1.10:1-3.5
phone docker 5 $O $B stop:192.168.1.10:0:1-3; phone home 9 $O $B all:1-5; phone long 14 $O $B all:1-99; phone net 5 $O $B down:1.1.1.1:1-3 down:8.8.8.8:1-3; phone dns 3 $O $B down:1.1.1.1:0-9
wait $P; P=""
phone away 6 $O list:/t/away.txt all:1-3 down:203.0.113.5:4-9 ; phone vps 6 $O list:/t/away.txt down:1.1.1.1:1-3 down:8.8.8.8:1-3 down:203.0.113.5:1-3 down:203.0.113.6:1-3; phone blip 4 $O $B down:192.168.1.10:8096:1-1.25; phone many 5 $O $B down:192.168.1.10:1-9 down:192.168.1.11:1-9 down:192.168.1.12:1-9 down:192.168.1.13:1-9; phone smsfail 5 $O $B down:192.168.1.1:1-9 smsfail:2
phone silent 6 $O $B down:192.168.1.1:1-9 silentsms; 
phone status 4 $O $B sms:2:+447700900123:Status sms:2.5:+447700900999:status sms:3:07700900123:hello; phone night 4 $O $B down:192.168.1.1:1-9 hour:2 ; phone nobeep 4 $O $B down:192.168.1.1:1-9 set:beep=0
phone rep 3 $O list:/t/rep.txt stop:192.168.1.10:8096:1-9; phone test 3 $O $B "menu:1:Send a test text"
wait $P; P=""
phone first 3 "ans:12345|+47 412 34 567"; phone cancel 2 "ans:-"
phone add 3 $O "menu:0.5:Add a service" "menu:1:Add a service" "menu:1.5:Add a service" "ans:2|=|192.168.7.9|=|7|Bad [x]|1.2.3|192.168.7.9|0|7878|Media box|8|Gone|192.168.7.99|80|0" down:192.168.7.99:0-9
phone change 3 $O list:/t/four.txt key:0.4:down "menu:0.5:Change this one" "ans:Films|192.168.1.12|=" ; phone remove 3 $O $B "menu:0.5:Remove this one" "ans:1"; phone netoff 3 $O list:/t/one.txt "menu:0.5:Internet check" down:192.168.1.10:1-9
phone web 3 $O "menu:0.5:Load a list" "ans:0|http://192.168.1.5:4046/list|1" web:/w/examples/n95watch.txt; phone web404 2 $O $B "menu:0.5:Load a list" "ans:0|192.168.1.5/nofile"; phone junk 2 $O $B "menu:0.5:Load a list" "ans:0|192.168.1.5/x" web:/t/junk.txt
phone odd 3 $O "menu:0.5:Load a list" "ans:1|1" card:/t/odd.txt; phone lots 5 $O list:/t/many.txt "menu:2:Send a test text"; phone quiet 2 $O $B "menu:0.5:Quiet hours" "ans:22|6"
phone keys 4 $O $B size:320x240 $(for i in $(seq 40); do echo key:1.$((i+10)):down; done) key:1.6:select key:1.7:right key:1.8:up key:2.5:right "ans:0"
wait $P $SLOW
is(){ if eval "$2"; then echo "PASS $1"; else echo "FAIL $1"; F=1; fi; }
c(){ grep -c "^TEXT" $T/o_$1; }; has(){ grep -qE -- "$2" $T/o_$1; }
is "all well: no texts, no beeps" '[ $(c ok) = 0 ] && has ok "BEEPS \[\]"'
is "one service silent: one alarm, one all clear, two beeps" '[ $(c one) = 2 ] && has one "TEXT.*DOWN: Jellyfin\. $" && has one "UP again: Jellyfin\. All OK" && has one "BEEPS .*down.*up"'
is "one service refuses: same" '[ $(c refused) = 2 ] && has refused "TEXT.*DOWN: Jellyfin"'
is "server off: one text for all its services" '[ $(c server) = 2 ] && has server "DOWN: Media server \(5 services\)" && has server "UP again: Media server \(5 services\)\. All OK"'
is "all services of a server refuse: one text" '[ $(c docker) = 2 ] && has docker "DOWN: Media server \(5"'
is "power cut: one text, joins Wi-Fi again, all clear" '[ $(c home) = 2 ] && has home "TEXT.*Nothing at home answers" && has home "Home answers again\. All OK" && ! has home "joins.: 1[,}]"'
is "long power cut: one text only" '[ $(c long) = 1 ]'
is "internet stops: right words" '[ $(c net) = 2 ] && has net "TEXT.*DOWN: Internet"'
is "home internet stops: VPS servers are not blamed" '[ $(c vps) = 2 ] && has vps "TEXT.*DOWN: Internet\. $" && has vps "UP again: Internet\. All OK"'
is "VPS stops: one text, by name" 'has away "TEXT.*DOWN: VPS \(2 services\)" && has away "Nothing at home"'
is "one internet address silent: no text" '[ $(c dns) = 0 ]'
is "short blip: no text" '[ $(c blip) = 0 ]'
is "four servers off: still one text" '[ $(c many) = 1 ] && has many "TEXT.*(Media server|more)"'
is "text fails twice: gets there once" '[ $(c smsfail) = 1 ]'
is "mobile network silent: no freeze" 'has silent "gave up" && has silent STATE'
is "fault that comes and goes: never more than 12 texts" '[ $(c flap) = 12 ] && has flap "Last text today" && has flap "text limit"'
is "STATUS answers the owner only" '[ $(c status) = 1 ] && has status "TEXT.*All OK, 13 up\. Phone battery 71%"'
is "night: text, but no beep" '[ $(c night) = 1 ] && has night "BEEPS \[\]"'
is "beeps off: text, no beep" '[ $(c nobeep) = 1 ] && has nobeep "BEEPS \[\]"'
is "server part gets a report" 'has rep "PATH /b\?t=.*&v=3&.*w=DOWN1&"'
is "test text" '[ $(c test) = 1 ] && has test "Test from N95 Watch\. All OK"'
is "first start: refuses a bad number, keeps a foreign one" 'has first "FILE owner .\+4741234567"'
is "set up cancelled: says so" 'has cancel "Not set up"'
is "add by hand: tests, groups by server, refuses bad input" 'has add "FILE list .*\[Media box\] 192.168.7.9.r.nJellyfin, 8096.r.nBad \(x\), 7878" && has add "Four|four numbers" && has add "Save it anyway" && ! has add "Gone, 80" && has add "192\.168\.7\."'
is "change a service to a new address" 'has change "\[Films\] 192.168.1.12.r.nFilms, 32400" && ! has change "FILE list.*Plex"'
is "remove a whole server" 'has remove "Remove Media server and its 5" && ! has remove "FILE list.*Jellyfin"'
is "internet check off, one server: plain words" 'has netoff "internet = off" && has netoff "TEXT.*DOWN: NAS"'
is "list from a web address" 'has web "Use this list\? 12 services on 5 servers" && has web "FILE list.*Office server" && has web "web=http://192.168.1.5:4046/list"'
is "missing page: old list stays" 'has web404 "Not loaded" && has web404 "FILE list.*Jellyfin"'
is "page is not a list: old list stays" 'has junk "No services" && has junk "FILE list.*Jellyfin"'
is "messy list from the card: good lines used, bad ones named" 'has odd "Not used: bad line" && has odd "Use this list\? 2 services on 2 servers" && has odd "report = 192.168.1.5:4045"'
is "60 services in a list: takes the first 50, plus the internet" 'has lots "TEXT.*All OK, 51 up"'
is "quiet hours are saved" 'has quiet "quiet_from=22" && has quiet "quiet_to=6"'
is "keys and another screen size" 'has keys "Stop the alarm" && has keys STATE'
is "never more than one connection open" '! grep -h "^STATE" $T/o_* | grep -v "peak.: [01]\b"'
is "pictures and drawing had no errors" '! grep -lE "picture|draw " $T/o_*'
is "no program errors" '! grep -l "Traceback\|Error:" $T/o_*'
[ $F = 1 ] && { echo; tail -n 9 $T/o_* | cut -c1-700; }; exit $F

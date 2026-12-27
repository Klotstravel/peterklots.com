# web.sh ГОД ФАЙЛ - лёгкая копия для сайта и картинка-заставка
O=/home/claude/peterklots.com/travel/video; mkdir -p $O
ffmpeg -v error -y -i "$2" -c:v libx264 -crf 27 -preset veryfast -profile:v high -pix_fmt yuv420p -g 60 -c:a aac -b:a 128k -movflags +faststart -map_metadata -1 /tmp/w$1.mp4 2>/dev/null && mv /tmp/w$1.mp4 $O/$1.mp4
ffmpeg -v error -y -ss 1.2 -i "$2" -frames:v 1 -vf scale=720:-2 -q:v 5 $O/$1.jpg

Y=$1; export OMP_NUM_THREADS=1; N=$(python3 yr.py n $Y); H=$((N/2)); python3 yr.py r $Y 0 $H y1.mp4 & python3 yr.py r $Y $H $N y2.mp4 & wait
printf "file y1.mp4\nfile y2.mp4\n">ly.txt; D=$(python3 -c "print($N/30)"); S=$(python3 -c "print($N/30-3.1)")
ffmpeg -v error -y -f concat -i ly.txt -i /mnt/user-data/uploads/75a42a90-sub_clair-no-copyright-607561.mp3 -map 0:v -map 1:a -c:v copy -af "volume=-3.5dB,afade=t=out:st=$S:d=3" -t $D -c:a aac -b:a 192k -map_metadata -1 -movflags +faststart "Moi puteshestviya $Y.mp4"

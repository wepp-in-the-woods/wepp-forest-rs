set -eu
rev=b03b7b644b81e961e775778fec672f6aa5e6e8e7
for name in frwatc watbal_hourly; do
    git -C "$1" show "$rev:src/$name.for" > "$Z/$name.for"
done
{
cat <<'F'
      program compare
      real thetdr(1,1), frzw(1,1), frozen(1,1), soilf(1,1)
      i = 1
      iplane = 1
      thetdr(1,1) = 0.1494517
      sumfzd = 0.0006098852847460684
      sumice = 0.0
F
sed -n '127,129p' "$Z/frwatc.for"
sed -n '1214,1215p' "$Z/watbal_hourly.for"
cat <<'F'
      print *, frzw(1,1), soilf(1,1)
      if (soilf(1,1).ne.0.0) stop 1
      end
F
} > "$Z/native.for"
gfortran -O0 "$Z/native.for" -o "$Z/native"
"$Z/native"

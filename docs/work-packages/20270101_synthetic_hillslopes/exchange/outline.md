# When does soil have room for more water?

Draft · 1 January 2027 · WEPP Forest-RS 1872d074 · Synthetic 7–13 January 1980

A six-hour storm sent 4,714 kg of sediment off a hillside with forest below a burn. Updating the surface and soil together every ten minutes cut delivery to 295 kg. Why did the model change its answer? We repeated the storm with the same wet start and the same hourly erosion calculation. The key difference was when the model allowed rain and runoff to use space that opened in the soil.

## Follow water into the forest

Show the rectangular hillside and the storm hour by hour. Water crosses rock from 0–100 m, picks up soil on burned ground from 100–200 m, then runs into two forest sections. The upper two layers of soil limit how much water can soak in. Water can move deeper or sideways, leaving room for more. During 09:00–10:00, 50 mm fell. Show paired ten-minute volumes at 200–250 m. With hourly exchange the surface calculation had spent its 252 m³ allowance by 09:40. With more frequent exchanges it could use more of the space opening in the soil. The two runs began the storm with the same water. By 09:00 they already differed slightly.

## Separate the clocks

Hold surface routing at ten minutes. Change how often soil and surface exchange water while keeping the number of steps inside soil fixed. Show hourly through ten-minute exchanges. Changing internal steps alone barely moved delivery. Withhold new space between hours as a diagnostic. Locate the first different uptake and show how less flow at 250 m causes more settling before the outlet. Show water, mass and storage together. Distinguish calculation time from rainfall and reporting intervals.

## Which hours matter?

Recalculate only the wet lead-in, only the peak hour, then the peak and following hour. Updating only the peak left an extra 89 m³ of runoff in the next hour. Explain how water remaining on the surface and runoff from uphill reach the outlet. Compare with the existing automatic rule, which reacts to rising inputs and completed outflow.

## Where do finer calculations agree?

Fix the surface and internal soil calculations at one minute. Repeat the exchange comparison. In the worked example no water or sediment reaches the outlet with five-minute exchanges or shorter. Distinguish a dry outlet from zero erosion uphill. Check the half-minute result. Compare the shorter 60 mm storm and the alternative burned lower strip. Summarize nine shapes, two covers and two storms. Compare whole-hill deposition and delivery separately. Show exceptions, avoid claims about field accuracy and state the implication for the next mapped example. No production change.

## Revised decision question after operator direction

Should connected rectangular hillsides use the same adaptive soil exchange rule? Use only rectangles to decide. Keep a 10-minute surface step and hourly erosion. When rain reaching the ground rises, exchange water every ten minutes that hour and the next. A rise in completed runoff triggers the next two hours. Use hourly exchanges otherwise. Exclude single sections.

Lead with the matched rectangular 100 mm example, then explain first divergence, feedback and which hours matter. Separate hourly, adaptive, fixed ten minutes and finer sensitivity calculations. Check all 12 rectangle and storm combinations. Show where a shorter step reverses the direction. Finish with 46 years each on the five Blackwood rectangles and clean release costs. With daily deposition capture rising from 70.29% to 87.88% and daily outlet sediment gap falling from 10.71% to 3.24%, recommend adaptive for connected rectangles if cost holds. Hourly water differences worsen on 350 and 581. Keep the remaining difference from fixed ten minutes, exceptions, and the absence of field validation visible. The study makes no production change.

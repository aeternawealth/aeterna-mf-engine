# Third-party notices

## Chavanni

https://github.com/shantanugoel/chavanni

Adapted in `family/money.py` (the money-weighted return) and `family/lookthrough.py` (fund overlap, seeing through funds to
companies, effective number of holdings), and in `engine/share_prices.py` (where NSE's daily files are, and how its notices of splits
and bonuses are worded). Each file says what was taken and what was changed.

MIT License

Copyright (c) 2026 Shantanu Goel

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## EFF long word list

https://www.eff.org/dice

`family/words.txt` is the Electronic Frontier Foundation's list of 7,776 words for passphrases, unchanged, used under the
Creative Commons Attribution licence (CC BY 3.0 US, https://creativecommons.org/licenses/by/3.0/us/).

## Monido

https://github.com/stanislav-petryashov/monido (MIT). An idea only, credited in `family/history.py`: growth is worked out
where the money added is known, and left out where it is not. No code was copied.

## captn3m0/india-mutual-funds-info

https://github.com/captn3m0/india-mutual-funds-info, commit f947924836d6d53dc238d077c77b9cafdd772a9a (25 Dec 2026).

- `engine/portfolio_open/`: its downloaders and sheet parser (`src/portfolio`), copied; `amcs/choice.py` is ours.
- `engine/portfolios.py` can read the parsed holdings the project publishes, as a last source; what it takes is saved as
  `data/holdings/<month>/published_<fund house>.csv.gz`.

MIT License:

Copyright Abhay Rana

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## PDF.js

https://github.com/mozilla/pdf.js, version 4.10.38

`site/sections/pdfjs/` is Mozilla's PDF.js (the legacy build), unchanged apart from the file names, used under the Apache License 2.0
(`site/sections/pdfjs/LICENSE`). /portfolio-tracker/ opens a visitor's PDF statements with it, in the visitor's own browser.

## casparser

https://github.com/codereverser/casparser

`site/sections/tracker_files.js` follows casparser's description of how the registrars' and depositories' statements are laid out,
and the tests compare the two readers.

MIT License

(MIT)

Copyright (c) 2020 Sandeep Somasekharan <codereverser@gmail.com>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

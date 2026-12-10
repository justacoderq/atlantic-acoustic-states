"""Krillion White Tide Pink: White Tide with every section header and title band pink. Section 07 stays gold."""
from themes.krillion_white_tide import theme as white

# lower specificity than White Tide's section 07 rules, so 07 stays gold
theme = {**white, 'css': white['css'].replace('#def1fa', '#fde3ec') + '.num{background:#e8346f}.num+h2{--h:#d42863}'}

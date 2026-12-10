"""Krillion White Tide Blue: White Tide with every section header blue. Section 07 stays gold."""
from themes.krillion_white_tide import theme as white

# lower specificity than White Tide's section 07 rules, so 07 stays gold
theme = {**white, 'css': white['css'] + '.num.pink{background:#0b93c4}.num.pink+h2{--h:#0980ab}'}

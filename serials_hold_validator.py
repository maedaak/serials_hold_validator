"""
serials_hold_validator.py

NACSIS-CATの雑誌所蔵の形式をチェックする ver 1.1
"""

import re
import sys

START_TAG = '<Ng>'
END_TAG = '</Ng>'


def serials_hold_validator(hlv):
    plus_mark = 0
    rtncd = 0
    checked_vol_all = ""
    checked_split_vols = []
    if hlv == '*':
        checked_vol_all = '*'
    else:
        if hlv.endswith("+"):
            hlv = hlv[:-1]
            plus_mark = 1
        for split_vol in hlv.split(";"):
            rtncd_split_vol, checked_split_vol = check_vol(split_vol)
            if rtncd_split_vol == 1:
                rtncd = 1
            checked_split_vols.append(checked_split_vol)
        checked_vol_all = ';'.join(checked_split_vols)
        if plus_mark:
            checked_vol_all = checked_vol_all + '+'
    return (rtncd, checked_vol_all)

def check_order(hlv):
    bad_positions = []
    # \d+-\d+ のパターンを走査
    for match in re.finditer(r"(\d+)-(\d+)", hlv):
        left = int(match.group(1))
        right = int(match.group(2))
        if right <= left:
            bad_positions.append((match.start(), match.end()))

    # \d+,\d+ のパターンを走査
    for match in re.finditer(r"(\d+),(\d+)", hlv):
        left = int(match.group(1))
        right = int(match.group(2))
        if match.start() == 0:
            if (
                match.end() < len(hlv)
                and hlv[match.end()] == "("
                and (match.end() + 1 == len(hlv) or hlv[match.end() + 1] != ")")
            ):
                continue
        # 逆順と、連番をカンマで個別に列挙した場合をエラーにする。
        if right < left or right == left + 1:
            bad_positions.append((match.start(), match.end()))

    # 2種類の検査結果が同じ数字を含む場合があるため、重なる範囲をまとめてタグの二重付けを防ぐ。
    merged_positions = []
    for start, end in sorted(bad_positions):
        if merged_positions and start < merged_positions[-1][1]:
            merged_positions[-1] = (
                merged_positions[-1][0],
                max(merged_positions[-1][1], end),
            )
        else:
            merged_positions.append((start, end))

    # タグ挿入で後続の位置がずれないよう、元の文字列から順に組み立てる。
    checked = []
    previous_end = 0
    for start, end in merged_positions:
        checked.append(hlv[previous_end:start])
        checked.append(START_TAG + hlv[start:end] + END_TAG)
        previous_end = end
    checked.append(hlv[previous_end:])
    return (1 if merged_positions else 0), ''.join(checked)

def check_vol(vol):
    rtncd = 0
    switch = 0
    token = ""
    checked_vol = []
    rtncd = 0
    part_of_vols = vol.split(",")
    part_of_vols_size = len(part_of_vols) - 1

    for i, part_of_vol in enumerate(part_of_vols):
        number = ""
        # 4(4,7,9) のような形式に対応させる
        # 4(4
        if (re.match(r"^\d+\(", part_of_vol)) and not (part_of_vol.endswith(')')):
            if i != part_of_vols_size:
                token = token + part_of_vol + ','
                switch = 1
                continue
        if switch == 1:
            # 9)
            if (not re.match(r"^\d+\(", part_of_vol)) and part_of_vol.endswith(')'):
                part_of_vol = token + part_of_vol
                switch = 0
                token = ""
            # 7
            elif i == part_of_vols_size:
                part_of_vol = token + part_of_vol
            else:
                token = token + part_of_vol + ','
                continue
        if re.match(r"^\d+$", part_of_vol):
            checked_vol.append(part_of_vol)
        elif re.match(r"^\d+\-\d+$", part_of_vol):
            checked_vol.append(part_of_vol)
        elif re.match(r"^\d+\(\)\-\d+\(\)$", part_of_vol):
            checked_vol.append(part_of_vol)
        elif re.match(r"^\d+\(.*\)$", part_of_vol):
            checked_number = []
            number = part_of_vol
            vol = re.search(r"^\d+", number).group()
            number = re.sub(r"^\d+\(", "", number)
            number = number[:-1]
            for part_of_number in number.split(","):
                if re.match(r"^\d+$", part_of_number):
                    checked_number.append(part_of_number)
                elif re.match(r"^\d+\-\d+$", part_of_number):
                    checked_number.append(part_of_number)
                elif part_of_number == "":
                    checked_number.append(part_of_number)
                else:
                    rtncd = 1
                    work = START_TAG + part_of_number + END_TAG
                    checked_number.append(work)
            work = vol + '(' + ','.join(checked_number) + ')'
            checked_vol.append(work)
        else:
            rtncd = 1
            work = START_TAG + part_of_vol + END_TAG
            checked_vol.append(work)
    result = ','.join(map(str, checked_vol))
    order_error, result = check_order(result)
    if order_error:
        rtncd = 1
    return (rtncd, result)


if __name__ == '__main__':
    infile = open(sys.argv[1], "r", encoding="utf-8")
    # infile = open("testinput.txt", "r", encoding="utf-8")
    for line in infile:
        line = line.rstrip("\n")
        code, checked = serials_hold_validator(line)
        print(code, checked)
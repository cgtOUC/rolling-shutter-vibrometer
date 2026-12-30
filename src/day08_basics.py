"""Day 8: Python 基础语法练习。

参考手册第 8 天要求：独立写出两个脚本/函数
1. 从 1 加到 100 并打印结果
2. 定义一个函数判断一个数是否为素数

运行：
    python src/day08_basics.py
"""

from typing import Iterable, List


def sum_1_to_100() -> int:
    """用循环计算 1 + 2 + ... + 100。"""
    total = 0
    for i in range(1, 101):
        total += i
    return total


def is_prime(n: int) -> bool:
    """判断整数 n 是否为素数。

    素数定义：大于 1，且除 1 和自身外不能被其他正整数整除。
    只需检查到 sqrt(n)，并跳过偶数即可。
    """
    if not isinstance(n, int):
        raise TypeError("n 必须是整数")
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    divisor = 3
    while divisor * divisor <= n:
        if n % divisor == 0:
            return False
        divisor += 2
    return True


def primes_in_range(start: int, end: int) -> List[int]:
    """返回 [start, end] 区间内的全部素数。"""
    return [n for n in range(start, end + 1) if is_prime(n)]


def show_list_and_dict() -> None:
    """演示列表与字典的基本用法（手册第 8 天知识点）。"""
    samples = [2, 9, 17, 25, 97]
    result = {n: ("素数" if is_prime(n) else "非素数") for n in samples}
    print("列表遍历:", [(n, result[n]) for n in samples])
    print("字典键:", list(result.keys()))


def main() -> None:
    total = sum_1_to_100()
    print(f"1 到 100 的和 = {total}")
    assert total == 5050, "求和结果应为 5050"

    print("100 以内的素数:", primes_in_range(2, 100))
    show_list_and_dict()

    # 边界与典型值自检
    expected = {0: False, 1: False, 2: True, 3: True, 4: False,
                9: False, 17: True, 25: False, 97: True, 100: False}
    for n, want in expected.items():
        got = is_prime(n)
        assert got == want, f"is_prime({n}) 应为 {want}"
    print("素数判断自检通过")


if __name__ == "__main__":
    main()

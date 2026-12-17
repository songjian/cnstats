from tabulate import tabulate


def test_table_format():
    sample_data = [
        ["指标 A", "A01", "202201", "100.5"],
        ["指标 B", "B02", "202202", "200.0"],
        ["测试长文本指标名称对齐情况", "C03", "202203", "300.75"],
    ]
    headers = ["指标名称", "指标代码", "查询日期", "数值"]

    output = tabulate(sample_data, headers=headers, tablefmt="pretty")
    lines = output.splitlines()
    assert lines[0].startswith("+---")
    assert "指标名称" in output
    assert "测试长文本指标名称对齐情况" in output
    assert "300.75" in output
    # 验证表格边框行长度一致
    border_lines = [line for line in lines if line.startswith("+---")]
    assert len(border_lines) == 3
    assert len({len(line) for line in border_lines}) == 1

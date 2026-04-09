def min_cash_flow(balances):
    """
    balances: dictionary {user_id: net_amount}
    +ve means user should receive
    -ve means user should pay
    """

    result = []

    while True:
        max_credit = max(balances, key=balances.get)
        max_debit = min(balances, key=balances.get)

        if abs(balances[max_credit]) < 0.01 and abs(balances[max_debit]) < 0.01:
            break

        amount = min(
            balances[max_credit],
            -balances[max_debit]
        )

        balances[max_credit] -= amount
        balances[max_debit] += amount

        result.append({
            "from": max_debit,
            "to": max_credit,
            "amount": amount
        })

    return result
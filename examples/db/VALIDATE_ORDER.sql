CREATE OR REPLACE PROCEDURE VALIDATE_ORDER (
  p_order_amount IN NUMBER,
  p_final_amount OUT NUMBER,
  p_eligible OUT VARCHAR2
) IS
  v_discount_rate NUMBER := 0.10;
BEGIN
  IF p_order_amount > 10000 THEN
    p_eligible := 'Y';
    p_final_amount := p_order_amount * (1 - v_discount_rate);
  ELSE
    p_eligible := 'N';
    p_final_amount := p_order_amount;
  END IF;
END VALIDATE_ORDER;

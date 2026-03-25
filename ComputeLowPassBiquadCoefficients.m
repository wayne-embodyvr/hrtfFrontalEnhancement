function [a,b] = ComputeLowPassBiquadCoefficients(sample_rate, specification_frequency, attenuation)
    % Ensure the input parameters are valid
    assert(sample_rate > 0);
    assert(specification_frequency >= 0);
    assert(specification_frequency <= sample_rate / 2.0);
    assert(attenuation < 0);

    % Frequency of interest (in radians).
    w0 = 2 * pi * specification_frequency / sample_rate;

    % Q is the Q-factor.
    Q = 0.0;

    % Variable to handle the growth in power as one extra mult per iteration
    % across the polynomial coefficients.
    attenuation_to_a_power = 1.0;
    kPolynomialOrder = 4;kPolynomialCoefficients = [2.52730826376129e-06,0.00018737263228963,0.00618822707412605, 0.113947188715447, 0.999048314740445];
    % Add in each term in reverse order.
    for order = kPolynomialOrder:-1:0
        Q = Q + kPolynomialCoefficients(order + 1) * attenuation_to_a_power;
        attenuation_to_a_power = attenuation_to_a_power * attenuation;
    end

    % Intermediate storage of commonly used values.
    alpha = sin(w0) / (2.0 * Q);
    cos_w0 = cos(w0);

    % Filter coefficients.
    a0 = 1.0 + alpha;
    a1 = -2.0 * cos_w0;
    a2 = 1.0 - alpha;
    % Coefficients b0 and b2 will have the same value in this case.
    b0 = (1.0 - cos_w0) / 2.0;
    b1 = 1.0 - cos_w0;
    b2 = b0; 

    a = [a0, a1, a2];
    b = [b0, b1, b2];
end

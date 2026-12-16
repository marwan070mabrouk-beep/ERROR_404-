clc;
clear;
close all;

IMAGE_PATH = 'PIA24428.png';

A = imread(IMAGE_PATH);

% Convert to grayscale
if size(A,3) == 3
    A = rgb2gray(A);
end

% Resize to 256x256
A = imresize(A,[256 256]);

img = uint8(A);

% Display image
figure;
imshow(img);

title('NASA Perseverance Original Image');

disp(size(img));
%% Stage 2: Bit Extraction

bits = zeros(256,256,8);

for k = 1:8
    bits(:,:,k) = bitget(img,k);
end

% Display one pixel
pixel_value = img(128,128);

disp('Pixel Value:');
disp(pixel_value);

disp('Bits from MSB to LSB:');

disp(squeeze(bits(128,128,8:-1:1))');

%% Stage 3: UEP Encoding, BSC Channel, and Decoding

%% Stage 4: Run UEP Simulation for Three Channel Probabilities

P = [0.01 0.05 0.1];

BER_results = zeros(1,3);
MSE_results = zeros(1,3);
PSNR_results = zeros(1,3);

rng(1);  % Make results repeatable

for j = 1:length(P)

    p = P(j);

    out = zeros(256,256,'uint8');
    errors = 0;

    for k = 1:8

        b = bitget(img,k);

        if k >= 6
            coded = repmat(b,1,1,3);

            rx = xor(logical(coded), rand(size(coded)) < p);

            d = sum(rx,3) >= 2;

        else
            rx = xor(logical(b), rand(size(b)) < p);
            d = rx;
        end

        errors = errors + nnz(d ~= logical(b));

        out = bitset(out,k,uint8(d));

    end

    BER_results(j) = errors / (8*numel(img));

    diffImg = double(img) - double(out);

    MSE_results(j) = mean(diffImg(:).^2);

    PSNR_results(j) = 10*log10(255^2/MSE_results(j));

    % Display received image
    figure;
    imshow(out);
    title(['Received Image, p = ', num2str(p)]);

end

%% Display Results Table

Results = table(P', BER_results', MSE_results', PSNR_results', ...
    'VariableNames', {'p','BER','MSE','PSNR_dB'});

disp(Results);

%% Stage 5: Plot Performance Results

figure;

subplot(1,3,1);
plot(P, BER_results, '-o','LineWidth',2);
grid on;
xlabel('Bit Error Probability (p)');
ylabel('BER');
title('BER vs p');

subplot(1,3,2);
plot(P, MSE_results, '-o','LineWidth',2);
grid on;
xlabel('Bit Error Probability (p)');
ylabel('MSE');
title('MSE vs p');

subplot(1,3,3);
plot(P, PSNR_results, '-o','LineWidth',2);
grid on;
xlabel('Bit Error Probability (p)');
ylabel('PSNR (dB)');
title('PSNR vs p');

%% Stage 6: Compare UEP with Uncoded Transmission

BER_uncoded = zeros(1,3);
MSE_uncoded = zeros(1,3);
PSNR_uncoded = zeros(1,3);

for j = 1:length(P)

    p = P(j);

    out_uncoded = zeros(256,256,'uint8');

    for k = 1:8

        b = bitget(img,k);

        % All bits transmitted without protection
        rx = xor(logical(b), rand(size(b)) < p);

        out_uncoded = bitset(out_uncoded,k,uint8(rx));

    end

    errors_uncoded = nnz(out_uncoded ~= img);
    % Note: calculate BER per bit, not per pixel
    bit_errors = 0;

    for k = 1:8
        original_bit = bitget(img,k);
        received_bit = bitget(out_uncoded,k);
        bit_errors = bit_errors + nnz(original_bit ~= received_bit);
    end

    BER_uncoded(j) = bit_errors / (8*numel(img));

    diff_uncoded = double(img) - double(out_uncoded);

    MSE_uncoded(j) = mean(diff_uncoded(:).^2);

    PSNR_uncoded(j) = 10*log10(255^2/MSE_uncoded(j));

end

%% Comparison Table

Comparison = table(P', BER_results', BER_uncoded', ...
    MSE_results', MSE_uncoded', PSNR_results', PSNR_uncoded', ...
    'VariableNames', {'p','BER_UEP','BER_Uncoded', ...
    'MSE_UEP','MSE_Uncoded','PSNR_UEP','PSNR_Uncoded'});

disp(Comparison);

%% Stage 7: UEP vs Uncoded Comparison Plots

figure;

subplot(1,3,1);
plot(P, BER_results, '-o', 'LineWidth', 2);
hold on;
plot(P, BER_uncoded, '-s', 'LineWidth', 2);
grid on;
xlabel('Channel Error Probability (p)');
ylabel('BER');
title('BER Comparison');
legend('UEP','Uncoded');

subplot(1,3,2);
plot(P, MSE_results, '-o', 'LineWidth', 2);
hold on;
plot(P, MSE_uncoded, '-s', 'LineWidth', 2);
grid on;
xlabel('Channel Error Probability (p)');
ylabel('MSE');
title('MSE Comparison');
legend('UEP','Uncoded');

subplot(1,3,3);
plot(P, PSNR_results, '-o', 'LineWidth', 2);
hold on;
plot(P, PSNR_uncoded, '-s', 'LineWidth', 2);
grid on;
xlabel('Channel Error Probability (p)');
ylabel('PSNR (dB)');
title('PSNR Comparison');
legend('UEP','Uncoded');

%% Stage 8: Theoretical UEP Performance

q = 3*P.^2 - 2*P.^3;

BER_theoretical = (3*q + 5*P)/8;

MSE_theoretical = 21504*q + 341*P;

PSNR_theoretical = 10*log10(255^2 ./ MSE_theoretical);

Theory_Comparison = table(P', BER_theoretical', ...
    MSE_theoretical', PSNR_theoretical', ...
    'VariableNames', {'p','BER_Theory','MSE_Theory','PSNR_Theory'});

disp('Theoretical Results:');
disp(Theory_Comparison);

%% Stage 9: Save Project Results

if ~exist('UEP_Results','dir')
    mkdir('UEP_Results');
end

% Save all numerical results
writetable(Results,'UEP_Results/UEP_Results.csv');
writetable(Comparison,'UEP_Results/UEP_vs_Uncoded.csv');
writetable(Theory_Comparison,'UEP_Results/Theoretical_Results.csv');

% Save original and received images
imwrite(img,'UEP_Results/Original_Image.png');
imwrite(out,'UEP_Results/Received_Image.png');

% Save all open figures
figures = findall(groot,'Type','figure');

for i = 1:length(figures)
    saveas(figures(i), ...
        ['UEP_Results/Figure_' num2str(i) '.png']);
end

disp('All project results saved successfully!');

%% UEP Image Transmission over a Binary Symmetric Channel (BSC)
% NASA Perseverance image experiment
% Save this script as: UEP_Simulation.m
%
% System:
%   - 256 x 256 grayscale image, 8 bits per pixel
%   - Bits 8, 7, and 6 are protected using a (3,1) repetition code
%   - Bits 5 through 1 are transmitted without coding
%   - BSC crossover probabilities: 0.01, 0.05, and 0.10
%   - Decoder uses majority voting for the protected bits
%
% The script calculates BER, MSE, and PSNR for UEP and uncoded
% transmission, compares simulation results with theoretical estimates,
% displays received images and error maps, and saves the outputs.

clc;
clear;
close all;

%% 1. Load and prepare the input image

IMAGE_PATH = 'PIA24428.png';   % Keep this image in the Current Folder

if ~isfile(IMAGE_PATH)
    error(['Image file not found: ', IMAGE_PATH, ...
        '. Upload PIA24428.png to the MATLAB Current Folder first.']);
end

A = imread(IMAGE_PATH);

% Convert RGB image to grayscale if necessary
if size(A, 3) == 3
    A = rgb2gray(A);
end

% Resize image to 256 x 256 pixels
A = imresize(A, [256 256]);
img = uint8(A);

[imageRows, imageCols] = size(img);
numberOfPixels = numel(img);
numberOfBits = 8 * numberOfPixels;

figure('Name', 'Original Image');
imshow(img);
title('NASA Perseverance Original Image');

disp('Image size:');
disp(size(img));

%% 2. Extract the eight bit planes

bits = zeros(imageRows, imageCols, 8);

for k = 1:8
    bits(:, :, k) = bitget(img, k);
end

% Display the binary representation of one sample pixel
pixel_value = img(128, 128);

disp('Sample Pixel Value:');
disp(pixel_value);

disp('Sample Pixel Bits (MSB to LSB):');
disp(squeeze(bits(128, 128, 8:-1:1))');

%% 3. Define channel probabilities and result arrays

P = [0.01 0.05 0.10];
numberOfCases = numel(P);

% UEP results
BER_results = zeros(1, numberOfCases);
MSE_results = zeros(1, numberOfCases);
PSNR_results = zeros(1, numberOfCases);

% Uncoded results
BER_uncoded = zeros(1, numberOfCases);
MSE_uncoded = zeros(1, numberOfCases);
PSNR_uncoded = zeros(1, numberOfCases);

% Store received images and error maps for every channel probability
UEP_received_images = zeros(imageRows, imageCols, numberOfCases, 'uint8');
Uncoded_received_images = zeros(imageRows, imageCols, numberOfCases, 'uint8');

UEP_error_maps = zeros(imageRows, imageCols, numberOfCases);
Uncoded_error_maps = zeros(imageRows, imageCols, numberOfCases);

% Reproducible random channel outcomes
rng(1);
%% 4. UEP transmission and decoding

% UEP uses a repetition code for the three most significant bits:
% bits 8, 7, and 6. Each protected bit is transmitted three times.
% The remaining five bits are transmitted once.

for j = 1:numberOfCases

    p = P(j);
    out = zeros(imageRows, imageCols, 'uint8');
    errors = 0;

    for k = 1:8

        % Extract bit plane k
        b = bitget(img, k);

        if k >= 6
            % Protected bit: repeat each bit three times
            coded = repmat(b, 1, 1, 3);

            % Pass the three copies through independent BSC channels
            rx = xor(logical(coded), rand(size(coded)) < p);

            % Majority-vote decoding
            d = sum(rx, 3) >= 2;

        else
            % Unprotected bit: transmit once through the BSC
            rx = xor(logical(b), rand(size(b)) < p);
            d = rx;
        end

        % Count decoded bit errors
        errors = errors + nnz(d ~= logical(b));

        % Reconstruct the received image
        out = bitset(out, k, uint8(d));
    end

    % Calculate performance metrics
    BER_results(j) = errors / numberOfBits;

    diffImg = double(img) - double(out);
    MSE_results(j) = mean(diffImg(:).^2);

    if MSE_results(j) == 0
        PSNR_results(j) = Inf;
    else
        PSNR_results(j) = 10 * log10(255^2 / MSE_results(j));
    end

    % Store received image and absolute error map
    UEP_received_images(:, :, j) = out;
    UEP_error_maps(:, :, j) = abs(double(img) - double(out));

    % Display received image and error map
    figure('Name', ['UEP Results, p = ', num2str(p)]);

    subplot(1, 2, 1);
    imshow(out);
    title(['UEP Received Image, p = ', num2str(p)]);

    subplot(1, 2, 2);
    imshow(UEP_error_maps(:, :, j), []);
    title(['UEP Absolute Error Map, p = ', num2str(p)]);
end

%% 5. Uncoded transmission (baseline for comparison)

% In the uncoded system, all eight bits are transmitted only once.
% No repetition coding or majority voting is used.

for j = 1:numberOfCases

    p = P(j);
    out_uncoded = zeros(imageRows, imageCols, 'uint8');
    bit_errors = 0;

    for k = 1:8

        b = bitget(img, k);

        % Transmit each bit once through the BSC
        rx = xor(logical(b), rand(size(b)) < p);

        % Count bit errors
        bit_errors = bit_errors + nnz(rx ~= logical(b));

        % Reconstruct the received image
        out_uncoded = bitset(out_uncoded, k, uint8(rx));
    end

    % Calculate performance metrics
    BER_uncoded(j) = bit_errors / numberOfBits;

    diff_uncoded = double(img) - double(out_uncoded);
    MSE_uncoded(j) = mean(diff_uncoded(:).^2);

    if MSE_uncoded(j) == 0
        PSNR_uncoded(j) = Inf;
    else
        PSNR_uncoded(j) = 10 * log10(255^2 / MSE_uncoded(j));
    end

    % Store received image and absolute error map
    Uncoded_received_images(:, :, j) = out_uncoded;
    Uncoded_error_maps(:, :, j) = abs(double(img) - double(out_uncoded));

    % Display received image and error map
    figure('Name', ['Uncoded Results, p = ', num2str(p)]);

    subplot(1, 2, 1);
    imshow(out_uncoded);
    title(['Uncoded Received Image, p = ', num2str(p)]);

    subplot(1, 2, 2);
    imshow(Uncoded_error_maps(:, :, j), []);
    title(['Uncoded Absolute Error Map, p = ', num2str(p)]);
end

%% 6. Create simulation results tables

Results = table(P', BER_results', MSE_results', PSNR_results', ...
    'VariableNames', {'p', 'BER', 'MSE', 'PSNR_dB'});

Uncoded_Results = table(P', BER_uncoded', MSE_uncoded', PSNR_uncoded', ...
    'VariableNames', {'p', 'BER', 'MSE', 'PSNR_dB'});

Comparison = table(P', ...
    BER_results', BER_uncoded', ...
    MSE_results', MSE_uncoded', ...
    PSNR_results', PSNR_uncoded', ...
    'VariableNames', {'p', ...
    'BER_UEP', 'BER_Uncoded', ...
    'MSE_UEP', 'MSE_Uncoded', ...
    'PSNR_UEP_dB', 'PSNR_Uncoded_dB'});

disp('UEP Simulation Results:');
disp(Results);

disp('Uncoded Simulation Results:');
disp(Uncoded_Results);

disp('UEP versus Uncoded Comparison:');
disp(Comparison);

%% 7. Plot UEP versus Uncoded performance

figure('Name', 'UEP versus Uncoded Comparison');

subplot(1, 3, 1);
plot(P, BER_results, '-o', 'LineWidth', 2);
hold on;
plot(P, BER_uncoded, '-s', 'LineWidth', 2);
grid on;
xlabel('Channel Error Probability (p)');
ylabel('BER');
title('BER Comparison');
legend('UEP', 'Uncoded', 'Location', 'northwest');

subplot(1, 3, 2);
plot(P, MSE_results, '-o', 'LineWidth', 2);
hold on;
plot(P, MSE_uncoded, '-s', 'LineWidth', 2);
grid on;
xlabel('Channel Error Probability (p)');
ylabel('MSE');
title('MSE Comparison');
legend('UEP', 'Uncoded', 'Location', 'northwest');

subplot(1, 3, 3);
plot(P, PSNR_results, '-o', 'LineWidth', 2);
hold on;
plot(P, PSNR_uncoded, '-s', 'LineWidth', 2);
grid on;
xlabel('Channel Error Probability (p)');
ylabel('PSNR (dB)');
title('PSNR Comparison');
legend('UEP', 'Uncoded', 'Location', 'best');

%% 8. Theoretical analysis

% Probability of an error after majority decoding of a 3-copy repetition code
q = 3 * P.^2 - 2 * P.^3;

% Theoretical BER for three protected bits and five unprotected bits
BER_theoretical = (3 * q + 5 * P) / 8;

% Approximate theoretical MSE model used in the project reference
MSE_theoretical = 21504 * q + 341 * P;

% Theoretical PSNR
PSNR_theoretical = 10 * log10(255^2 ./ MSE_theoretical);

Theory_Comparison = table(P', BER_theoretical', ...
    MSE_theoretical', PSNR_theoretical', ...
    'VariableNames', {'p', 'BER_Theory', 'MSE_Theory', 'PSNR_Theory_dB'});

disp('Theoretical Results:');
disp(Theory_Comparison);

%% 9. Compare simulation results with theoretical estimates

Theory_vs_Simulation = table(P', ...
    BER_results', BER_theoretical', ...
    MSE_results', MSE_theoretical', ...
    PSNR_results', PSNR_theoretical', ...
    'VariableNames', {'p', ...
    'BER_Simulation', 'BER_Theory', ...
    'MSE_Simulation', 'MSE_Theory', ...
    'PSNR_Simulation_dB', 'PSNR_Theory_dB'});

disp('Simulation versus Theoretical Results:');
disp(Theory_vs_Simulation);

%% 10. Save all project outputs

outputFolder = 'UEP_Results';

if ~exist(outputFolder, 'dir')
    mkdir(outputFolder);
end

% Save result tables as CSV files
writetable(Results, fullfile(outputFolder, 'UEP_Results.csv'));
writetable(Uncoded_Results, fullfile(outputFolder, 'Uncoded_Results.csv'));
writetable(Comparison, fullfile(outputFolder, 'UEP_vs_Uncoded.csv'));
writetable(Theory_Comparison, fullfile(outputFolder, 'Theoretical_Results.csv'));
writetable(Theory_vs_Simulation, fullfile(outputFolder, 'Theory_vs_Simulation.csv'));

% Save original image
imwrite(img, fullfile(outputFolder, 'Original_Image.png'));

% Save all UEP and uncoded received images and error maps
for j = 1:numberOfCases

    pText = strrep(num2str(P(j)), '.', '_');

    imwrite(UEP_received_images(:, :, j), ...
        fullfile(outputFolder, ['UEP_Received_p_', pText, '.png']));

    imwrite(Uncoded_received_images(:, :, j), ...
        fullfile(outputFolder, ['Uncoded_Received_p_', pText, '.png']));

    % Save error maps with automatic display scaling
    uepMap = UEP_error_maps(:, :, j);
    uncodedMap = Uncoded_error_maps(:, :, j);

    if max(uepMap(:)) > 0
        uepMap = uint8(255 * uepMap / max(uepMap(:)));
    else
        uepMap = uint8(uepMap);
    end

    if max(uncodedMap(:)) > 0
        uncodedMap = uint8(255 * uncodedMap / max(uncodedMap(:)));
    else
        uncodedMap = uint8(uncodedMap);
    end

    imwrite(uepMap, ...
        fullfile(outputFolder, ['UEP_Error_Map_p_', pText, '.png']));

    imwrite(uncodedMap, ...
        fullfile(outputFolder, ['Uncoded_Error_Map_p_', pText, '.png']));
end

% Save all open figures
figures = findall(groot, 'Type', 'figure');

for i = 1:numel(figures)
    saveas(figures(i), fullfile(outputFolder, ...
        ['Figure_', num2str(i), '.png']));
end

% Save key variables and results in one MATLAB MAT-file
save(fullfile(outputFolder, 'UEP_Workspace.mat'), ...
    'img', 'bits', 'P', ...
    'BER_results', 'MSE_results', 'PSNR_results', ...
    'BER_uncoded', 'MSE_uncoded', 'PSNR_uncoded', ...
    'UEP_received_images', 'Uncoded_received_images', ...
    'UEP_error_maps', 'Uncoded_error_maps', ...
    'Results', 'Uncoded_Results', 'Comparison', ...
    'Theory_Comparison', 'Theory_vs_Simulation');

disp(' ');
disp('All project results have been saved successfully.');
disp(['Check the folder: ', outputFolder]);

function gaindB = azimuthToGainL45(azimuth)
    negFac = (azimuth < 0) * -1 + (azimuth >= 0) * 1;
    twoDB = 2;
    if (azimuth >= -22.5 && azimuth < 22.5)
        gaindB = (negFac * twoDB / 22.5) * azimuth;
    elseif ((azimuth >= 22.5 && azimuth < 45) || (azimuth < -22.5 && azimuth >= -45))
        gaindB = (negFac * -twoDB / 22.5) * azimuth + 2 * twoDB;
    elseif ((azimuth >= 45 && azimuth < 90) || (azimuth < -45 && azimuth >= -90))
        gaindB = (negFac * twoDB / 45) * azimuth - twoDB;
    elseif ((azimuth >= 90 && azimuth < 135) || (azimuth < -90 && azimuth >= -135))
        gaindB = (negFac * -twoDB / 45) * azimuth + 3 * twoDB;
    elseif ((azimuth >= 135 && azimuth < 157.5) || (azimuth < -135 && azimuth >= -157.5))
        gaindB = (negFac * twoDB / 22.5) * azimuth - 6 * twoDB;
    elseif ((azimuth >= 157.5 && azimuth <= 180) || (azimuth < -157.5 && azimuth >= -180))
        gaindB = (negFac * -twoDB / 22.5) * azimuth + 8 * twoDB;
    else
        gaindB = 1;
    end
end

import numpy as np
import numbers
import itertools
def distributeB( Bsbcmax, Bkmin, Bkmax, Ek, fs, fsk ):
    """Allocation of bits to subbands.
 
    Input:
    Bsbcmax   (scalar) target baud rate
    Bkmin     (scalar) minimum subband bit length to take into consideration
    Bkmax     (scalar) maximum subband bit length to take into consideration
    Ek        (vector) error energies calculated for Bk=Bsbcmax for all k
    fs        (scalar) sampling rate of the input signal
    fsk       (vector) sampling rates per band (after decimation)

    Output:
    Bk_opt    (vector) Allocation of bits to subbands that was found to result in the lowest error
    """
    
    # https://github.com/pandas-dev/pandas/blob/v1.1.4/pandas/core/dtypes/common.py#L1223-L1262
    # used to check if our array is numeric
    def classes_and_not_datetimelike(*klasses): # -> Callable:
        """
        evaluate if the tipo is a subclass of the klasses
        and not a datetimelike
        """
        return lambda tipo: (
            issubclass(tipo, klasses)
            and not issubclass(tipo, (np.datetime64, np.timedelta64))
        )
    
    # check for erroneous input
    for num_in, el, err in zip([Bsbcmax, Bkmin, Bkmax, fs],
                               ["Bsbcmax", "Bkmin", "Bkmax", "fs"],
                               ["(target baud rate)", "(minimum subband bit length to take into consideration)", "(maximum subband bit length to take into consideration)", "(sampling rate of the input signal)"]):
        if not isinstance(num_in, numbers.Number):
            raise ValueError(f"Invalid input for {el} {err}!")
    
    for num_in, el, err in zip([Ek, fsk], ["Ek", "fsk"], ["(error energies calculated for Bk=Bsbcmax for all k)", "(sampling rates per band)"]):
        if not (np.ndim(num_in) == 1 and classes_and_not_datetimelike(np.number)(num_in.dtype.type)):
            raise ValueError(f"Invalid input for {el} {err}!")

    if Bkmin > Bsbcmax:
        raise ValueError('Minimum number of bits per band (Bkmin) must be at least Bsbcmax!')

    if Bkmax < Bsbcmax:
        raise ValueError('Maximum number of bits per band (Bkmax) must be at most Bsbcmax!')

    if len(Ek) != len(fsk):
        raise ValueError('Vectors Ek and fsk must both have one entry for each subband!')

    if not np.isclose( np.sum(fsk), fs ):
        raise ValueError('Sum of sampling rates per band (fsk) must equal input sampling rate (fs)!')

    ## extract parameters from input

    num_bands = len(Ek) # number of subbands
    Sk = fs / fsk       # subsampling rates
    
    ## find all possible allocations of B to each subband that fulfill the following criteria:
    # the available Baud rate is maximally exploited (but not exceeded)
    # the number of bits is at least Bkmin and at most Bkmax for each band

    # allowed number of bits for any one band
    Bk_range = np.arange(Bkmin, Bkmax+1)
    
    Bk_opt = None
    Bk_opt_E = np.inf
    # find all possible combinations
    for Bk_cand in itertools.product(Bk_range, repeat=num_bands):
        Bk_cand = np.array(Bk_cand)
        Bsbc = np.sum(Bk_cand / Sk)
        # discard those combinations where the available Baud rate is either exceeded or not fully used
        if np.isclose(Bsbcmax, Bsbc):
            # select the optimal bit allocation based on the estimated error variances
            EB = np.sum(Ek * 4.0**(Bsbcmax-Bk_cand))
            if EB < Bk_opt_E:
                Bk_opt_E = EB
                Bk_opt = Bk_cand
    return Bk_opt
(define (problem p04)
  (:domain blocks-complex)
  (:objects
    c1 c2 - crane
    t1 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (on a b)
    (on b c)
    (ontable c t1)
    (clear a)
  )
  (:goal (and
    (on c b)
    (on b a)
  ))
)
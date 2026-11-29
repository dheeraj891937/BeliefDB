(define (problem p07)
  (:domain blocks-complex)

  (:objects
    c1 c2 - crane
    t1 - table
    a b c d - block
  )

  (:init
    (handempty c1)
    (handempty c2)

    (on a b)
    (ontable b t1)
    (clear a)

    (on c d)
    (ontable d t1)
    (clear c)
  )

  (:goal
    (and
      (on a d)
      (on c b)
    )
  )
)
(define (problem p14)
  (:domain blocks-complex)

  (:objects
    c1 c2 c3 - crane
    t1 - table
    a b c d e f - block
  )

  (:init
    (handempty c1)
    (handempty c2)
    (handempty c3)

    ;; Tower 1
    (on a b)
    (ontable b t1)
    (clear a)

    ;; Tower 2
    (on c d)
    (ontable d t1)
    (clear c)

    ;; Tower 3
    (on e f)
    (ontable f t1)
    (clear e)
  )

  (:goal
    (and
      (on a d)
      (on c f)
      (on e b)
    )
  )
)